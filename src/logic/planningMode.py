"""Planning and execution mode."""

import asyncio
from datetime import date
from typing import Callable

from logic.agentHarness import AgentHarness
from logic.agentInfo import AgentInfo, AgentPool, AgentRole, AgentStatus
from logic.globals import Globals
from logic.llm_limits import MAX_CONCURRENT_AGENTS
from logic.modelConfig import ModelConfig
from logic.plan import Plan
from logic.tools import Tools
from logic.view import View


class PlanningMode:
    """Plans, reviews, and executes dependency-ordered agent definitions."""

    def __init__(
        self,
        pool: AgentPool,
        on_chat_handoff: Callable[[AgentInfo, str], None],
    ) -> None:
        self.pool = pool
        self.on_chat_handoff = on_chat_handoff
        self.plan: Plan | None = None
        self._run_id: int = 0

    def reset(self) -> None:
        self._run_id += 1
        self.plan = None

    def prepare(self, plan: Plan) -> str:
        plan.validate_tools(set(Tools.tool_dict) - {"make_agent"})
        created: list[AgentInfo] = []
        try:
            for spec in plan.execution_order:
                created.append(self.pool.create(spec))
        except Exception:
            for info in created:
                self.pool.agents.pop(info.name, None)
            raise

        self.plan = plan
        from logic.application import _append_report

        _append_report(
            "plan.md",
            (
                "# Plan\n\n"
                f"**LLM:** `{ModelConfig.capstone_model()}` "
                f"{date.today():%m/%d/%Y}\n\n"
                f"```text\n{plan.to_display_text().rstrip()}\n```"
            ),
        )
        View.show_status("Plan can run: please review")
        return plan.to_display_text()

    async def run(self, *, speak_response: bool = True) -> str | None:
        plan = self.plan
        if plan is None:
            View.show_status("No plan is ready to run.")
            return None

        capstone = next(
            (
                info
                for info in self.pool.agents.values()
                if info.role is AgentRole.WORKER and info.spec.capstone
            ),
            None,
        )
        if capstone is None:
            message = "ERROR: no capstone agent defined."
            View.show_status(message)
            View.show_agent_output(message)
            return message

        self._run_id += 1
        run_id = self._run_id
        View.agents_are_running = True
        self.pool.stop_requested = False
        try:
            while (
                capstone.status is not AgentStatus.SUCCEEDED
                and not self.pool.stop_requested
                and self._run_id == run_id
            ):
                ready = [
                    info
                    for info in self.pool.agents.values()
                    if info.role is AgentRole.WORKER
                    and info.status is not AgentStatus.SUCCEEDED
                    and not info.scheduled
                    and all(
                        self.pool.get(name).status is AgentStatus.SUCCEEDED
                        for name in info.spec.depends_on
                    )
                ]
                if not ready:
                    raise RuntimeError("No agent is ready to run.")
                for info in ready:
                    info.scheduled = True
                    info.status = AgentStatus.RUNNING
                View.show_status(
                    "Running agents: " + ", ".join(info.name for info in ready)
                )
                await self._run_batch(ready)
        except asyncio.CancelledError:
            View.show_status("Run canceled.")
            return None
        except ExceptionGroup as exc_group:
            details = "; ".join(str(err) for err in exc_group.exceptions)
            message = f"ERROR: plan execution failed: {details}"
            Globals.handleExcept(message)
            View.show_agent_output(message)
            return message
        except Exception as exc:
            message = f"ERROR: plan execution failed: {exc}"
            Globals.handleExcept(message)
            View.show_agent_output(message)
            return message
        finally:
            if self._run_id == run_id:
                View.agents_are_running = False

        if self.pool.stop_requested or self._run_id != run_id:
            return None
        if capstone.result is None:
            message = "ERROR: run ended before the capstone agent completed."
            View.show_status(message)
            View.show_agent_output(message)
            return message

        final_text = str(capstone.result.output)
        context = "\n\n".join(
            f"Agent {info.name} result:\n{info.result.output}"
            for info in self.pool.agents.values()
            if info.role is AgentRole.WORKER and info.result is not None
        )
        from logic.application import _append_report

        _append_report(
            "assistant_responses.md",
            f"# Response\n\n{final_text.rstrip()}",
        )
        View.show_status("Run complete. Chat is ready for your next prompt.")
        View.show_agent_output(f"capstone result: {final_text}")
        self.on_chat_handoff(capstone, context)
        return final_text

    async def _run_batch(self, infos: list[AgentInfo]) -> None:
        semaphore = asyncio.Semaphore(MAX_CONCURRENT_AGENTS)

        async def run_one(info: AgentInfo) -> None:
            async with semaphore:
                if self.pool.stop_requested:
                    return
                dependency_context = "".join(
                    (
                        f"\n--- Output from {name} ---\n"
                        f"{self.pool.get(name).result.output}\n"
                    )
                    for name in info.spec.depends_on
                )
                prompt = f"{dependency_context}\ninstructions:\n{info.spec.user_prompt}"
                try:
                    info.result = await AgentHarness.runAgent(
                        info.agent,
                        user_prompt=prompt,
                    )
                except Exception:
                    info.status = AgentStatus.FAILED
                    raise
                info.status = AgentStatus.SUCCEEDED

        async with asyncio.TaskGroup() as task_group:
            for info in infos:
                task_group.create_task(run_one(info), name=info.name)
