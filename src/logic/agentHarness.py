#agentHarness.py
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential
import typing

from pydantic_ai import Agent, RunUsage, UsageLimits

from logic.logger import Logger
from logic.llm_limits import (
    COUNT_INPUT_TOKENS_BEFORE_REQUEST,
    MAX_AGENT_INPUT_TOKENS,
    MAX_AGENT_INPUT_TOKENS_PER_REQUEST,
    MAX_AGENT_MODEL_REQUESTS,
    MAX_AGENT_OUTPUT_TOKENS,
    MAX_AGENT_TOOL_CALLS,
    MAX_AGENT_TOTAL_TOKENS,
)
from logic.view import View

class AgentHarness:
    _active_agent_counts: dict[str, int] = {}

    @staticmethod
    def is_transient_llm_error(exception: Exception) -> bool:
        """
        Returns True if the exception matches a server overload or connection 
        issue across Google, OpenAI, or Anthropic.
        """
        exc_name = type(exception).__name__
        
        # 1. Catch network layer drops & timeouts
        if exc_name in ["APIConnectionError", "APITimeoutError"]:
            return True
        if exc_name == "HTTPStatusError":
            response = getattr(exception, "response", None)
            status_code = getattr(response, "status_code", None)
            if isinstance(status_code, int):
                return status_code in (408, 429) or status_code >= 500
            
        # 2. Catch Anthropic & OpenAI server overloads / rate limits
        if exc_name in ["InternalServerError", "RateLimitError"]:
            return True
            
        # 3. Handle Google's specific 503 structure
        if exc_name == "APIError":
            return getattr(exception, "code", None) in [500, 503]
            
        # 4. Fallback string matching for safety (handles raw HTTP clients or older SDK versions)
        msg = str(exception).lower()
        if "503" in msg or "529" in msg or "overloaded" in msg or "timeout" in msg:
            return True
        return False
    
    @classmethod
    @retry(
    # NOTE: is_transient_llm_error is a @staticmethod, and it's wrapped in a
    # lambda here rather than passed by name directly. At the point this
    # decorator line runs (during class-body execution, top to bottom),
    # 'AgentHarness' doesn't exist as a name yet, and even a direct
    # 'is_transient_llm_error' reference would bind to the *staticmethod
    # descriptor* object rather than the plain function, which tenacity
    # cannot call. The lambda defers the AgentHarness.is_transient_llm_error
    # lookup until retry actually needs to test an exception, by which point
    # the class is fully defined and the descriptor resolves to the real
    # callable.
    retry=retry_if_exception(
        lambda exc: isinstance(exc, Exception)
        and AgentHarness.is_transient_llm_error(exc)
    ),
    stop=stop_after_attempt(4),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    reraise=True
    )
    async def runAgentX(
        cls,
        agent: Agent,
        user_prompt: str,
        message_history: list[typing.Any] | None = None,
        usage: RunUsage | None = None,
    ) -> typing.Any:
        """
        Run a pydantic agent against an LLM, but retry if the error is transient.
        If not a transient error, of if retries are exhausted the exception will
        be raised to the caller (who must handle it). Usage limits and failure
        logging are applied consistently to every agent run.
        """
        if message_history is None:
            message_history = []
        if usage is None:
            usage = RunUsage()
        try:
            result = await agent.run(
                user_prompt=user_prompt,
                message_history=message_history,
                usage=usage,
                usage_limits=UsageLimits(
                    request_limit=MAX_AGENT_MODEL_REQUESTS,
                    tool_calls_limit=MAX_AGENT_TOOL_CALLS,
                    input_tokens_limit=MAX_AGENT_INPUT_TOKENS,
                    per_request_input_tokens_limit=MAX_AGENT_INPUT_TOKENS_PER_REQUEST,
                    output_tokens_limit=MAX_AGENT_OUTPUT_TOKENS,
                    total_tokens_limit=MAX_AGENT_TOTAL_TOKENS,
                    count_tokens_before_request=COUNT_INPUT_TOKENS_BEFORE_REQUEST,
                ),
            )
        except Exception as exc:
            Logger.log_agent_failure(agent, usage, exc)
            raise

        if View.log_agents():
            Logger.log_agent_run(agent, user_prompt, result)
        return result

    @classmethod
    async def runAgent(
        cls,
        agent: Agent,
        user_prompt: str,
        message_history: list[typing.Any] | None = None,
    ) -> typing.Any:
        """
        Stupid python will not let me use runAgentX as a lambda and have the tenacity functionality. Hence this method.
        """
        if message_history is None:
            message_history = []
        usage = RunUsage()
        agent_name = agent.name
        if agent_name is None:
            return await cls.runAgentX(
                agent=agent,
                user_prompt=user_prompt,
                message_history=message_history,
                usage=usage,
            )

        active_counts = cls._active_agent_counts
        active_counts[agent_name] = active_counts.get(agent_name, 0) + 1
        try:
            View.show_active_agents(list(active_counts))
            return await cls.runAgentX(
                agent=agent,
                user_prompt=user_prompt,
                message_history=message_history,
                usage=usage,
            )
        finally:
            remaining = active_counts[agent_name] - 1
            if remaining:
                active_counts[agent_name] = remaining
            else:
                del active_counts[agent_name]
            View.show_active_agents(list(active_counts))
