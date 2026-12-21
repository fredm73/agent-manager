from pydantic_ai import Agent, RunUsage
from logic.view import View

class Logger:
    @classmethod
    def log_agent_failure(cls, agent: Agent, usage: RunUsage, exception: Exception) -> None:
        """Log failure details and any token usage reported before the failure."""
        hdr = f"{agent.name or 'Agent'} -- FAILED RUN"
        View.show_log_item(hdr, "")
        View.show_log_item("Error", f"{type(exception).__name__}: {exception}")
        View.show_log_item("Model Requests", str(usage.requests))
        View.show_log_item("Input Tokens", str(usage.input_tokens))
        View.show_log_item("Output Tokens", str(usage.output_tokens))
        View.show_log_item("Total Tokens", str(usage.total_tokens))
        View.show_log_item("Tool Calls", str(usage.tool_calls))
        View.show_log_item(
            "Usage Note",
            "Token counts are provider-reported; a rejected request may not include its token usage.",
        )

    @classmethod
    def log_agent_run(cls, agent: Agent, user_prompt: str, agent_result, *args, **kwargs):
        """
        log agent behavior after it has been run
        """
        # 0. Log Tool Results show hdr and prompt
        hdr = f"{agent.name or 'Agent'} -- COMPILED HISTORY & MESSAGES"
        View.show_log_item(hdr, '')
        View.show_log_item("Prompt", user_prompt)
        if not agent_result: #probably, agent was cancelled when its batch was cancelled.
            View.show_log_item("Result", "No result returned.")
            return None
        
        # 1. Trap and Log Messages & Compiled History (Prompts/Model Interchanges)
        View.show_log_item("Messages", "")
        for msg in agent_result.new_messages():
                View.show_log_item(' ', msg)

        # 2. Trap and Log Tool Calls / Tool Results 
        # (Inspecting the captured message nodes)
        for msg in agent_result.new_messages():
            if hasattr(msg, 'parts'):
                for part in msg.parts:
                    # Look for tool call signatures
                    if part.part_kind == 'tool-call':
                        View.show_log_item('TOOL CALL', f"{part.tool_name}: {part.args}")
                    
                    # Look for tool response signatures
                    elif part.part_kind == 'tool-return':
                        hdr = f"{agent.name or 'Agent'} -- TOOL RESULT"
                        View.show_log_item('TOOL RETURN', part.content)

        # 3. Trap and Log Token Usage
        usage = agent_result.usage()
        hdr = f"{agent.name or 'Agent'} -- TOKEN USAGE"
        View.show_log_item(hdr, ' ')
        View.show_log_item(' ', f"Request Tokens: {usage.request_tokens}")
        View.show_log_item(' ', f"Response Tokens: {usage.response_tokens}")
        View.show_log_item(' ', f"Total Tokens: {usage.total_tokens}")

        # 4. Trap and Log Final Result
        View.show_log_item('FINAL RESULT ', agent_result.output)

        return agent_result
