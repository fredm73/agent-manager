"""Application startup, execution modes, and mode transitions."""

import asyncio
import re
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Awaitable, Callable

from pydantic import BaseModel, ValidationError
from pydantic_ai.exceptions import UnexpectedModelBehavior

from logic.agentHarness import AgentHarness
from logic.agentInfo import AgentInfo, AgentPool, AgentRole, AgentStatus
from logic.agent_spec import AgentSpec
from logic.chatMode import ChatMode
from logic.globals import Globals
from logic.modelConfig import ModelConfig
from logic.plan import Plan
from logic.planningMode import PlanningMode
from logic.prompts import Prompts
from logic.collaborationMode import CollaborationMode, CollaborationSetup
from logic.tools import Tools
from logic.view import View


class ApplicationType(str, Enum):
    PLANNING = "Planning"
    CHAT = "Chat"
    COLLABORATION = "Collaboration"


class ApplicationPhase(str, Enum):
    READY = "ready"
    STARTING = "starting"
    PLAN_REVIEW = "plan_review"
    RUNNING = "running"
    CHAT = "chat"
    STOPPING = "stopping"


@dataclass(frozen=True, slots=True)
class ApplicationProfile:
    application_type: ApplicationType
    startup_output: type[BaseModel]
    startup_prompt: Callable[[], str]
    requires_plan_approval: bool = False


class PromptValidationError(Exception):
    """A startup result is invalid and can be corrected with a revised prompt."""


APPLICATION_PROFILES: dict[ApplicationType, ApplicationProfile] = {
    ApplicationType.PLANNING: ApplicationProfile(
        application_type=ApplicationType.PLANNING,
        startup_output=Plan,
        startup_prompt=lambda: Prompts.get_planner_prompt(),
        requires_plan_approval=True,
    ),
    ApplicationType.CHAT: ApplicationProfile(
        application_type=ApplicationType.CHAT,
        startup_output=AgentSpec,
        startup_prompt=lambda: Prompts.get_chat_setup_prompt(
            View.get_chat_setup()
        ),
    ),
    ApplicationType.COLLABORATION: ApplicationProfile(
        application_type=ApplicationType.COLLABORATION,
        startup_output=CollaborationSetup,
        startup_prompt=lambda: Prompts.get_collaboration_setup_prompt(),
    ),
}


class StartupWorkflow:
    """Runs the same typed startup step for every application profile."""

    def __init__(self, pool: AgentPool) -> None:
        self.pool = pool

    async def create_agents(
        self, profile: ApplicationProfile, user_prompt: str
    ) -> BaseModel:
        startup_info = self.pool.create(
            AgentSpec(
                agent_name=f"_startup_{profile.application_type.name.lower()}",
                model_name=ModelConfig.capstone_model(),
                system_prompt=profile.startup_prompt(),
            ),
            role=AgentRole.STARTUP,
            output_type=profile.startup_output,
        )
        try:
            result = await AgentHarness.runAgent(
                startup_info.agent,
                user_prompt=user_prompt,
            )
        except (ValidationError, UnexpectedModelBehavior) as exc:
            startup_info.status = AgentStatus.FAILED
            detail = exc.__cause__ if isinstance(exc, UnexpectedModelBehavior) else exc
            raise PromptValidationError(
                str(detail if detail is not None else exc)
            ) from exc
        startup_info.result = result
        startup_info.status = AgentStatus.SUCCEEDED
        return result.output


class ApplicationController:
    """Coordinates common startup, selected mode, handoffs, and stop/reset."""

    def __init__(self) -> None:
        self.pool = AgentPool()
        self.startup = StartupWorkflow(self.pool)
        self.chat_mode = ChatMode(self.pool)
        self.planning_mode = PlanningMode(self.pool, self._enter_chat_from_handoff)
        self.collaboration_mode = CollaborationMode(
            self.pool,
            self._enter_chat_from_handoff,
        )
        self._setup_handlers: dict[
            ApplicationType,
            Callable[
                [BaseModel, ApplicationProfile, str, bool, bool],
                Awaitable[str | None],
            ],
        ] = {
            ApplicationType.PLANNING: self._configure_planning,
            ApplicationType.CHAT: self._configure_chat,
            ApplicationType.COLLABORATION: self._configure_collaboration,
        }
        self.application_type = ApplicationType.CHAT
        self.phase = ApplicationPhase.READY
        self.chat_speech_ready = False
        self._active_task: asyncio.Task[Any] | None = None

    def initialize(self) -> None:
        View.stop_run = self.stop_run
        View.run_agents = self.run_plan
        View.submit_prompt_and_await_reply = self.submit_prompt_and_await_reply
        View.get_application_type = lambda: self.application_type.value
        View.speech_input_allowed = self.can_accept_speech_input
        View.speech_output_allowed = self.can_speak_output

    def select_application_type(self, value: str | ApplicationType) -> None:
        application_type = (
            value if isinstance(value, ApplicationType) else ApplicationType(value)
        )
        if application_type is self.application_type:
            return
        self.stop_run("application type changed.")
        self.application_type = application_type
        self._sync_type_to_view()

    async def submit_prompt(
        self,
        prompt: str,
        *,
        force_auto_run: bool = False,
        speak_response: bool = True,
        prompt_source: str = "text",
    ) -> str | None:
        if prompt_source == "speech" and not self.can_accept_speech_input():
            View.show_status(
                "Speech input is available only in Chat mode after a text prompt."
            )
            return None
        if not prompt.strip():
            View.show_status("Please enter a prompt.")
            return None
        if View.agents_are_running:
            View.show_status("Agents are already running: stop or wait for them to finish.")
            return None

        is_chat_turn = (
            self.phase is ApplicationPhase.CHAT
            and self.chat_mode.agent_info is not None
        )
        current_task = asyncio.current_task()
        self._active_task = current_task
        self.pool.active_task = current_task
        self.phase = (
            ApplicationPhase.RUNNING
            if is_chat_turn
            else ApplicationPhase.STARTING
        )
        View.agents_are_running = True
        View.show_running()
        try:
            if is_chat_turn:
                if prompt_source == "text" and not self.chat_speech_ready:
                    self.chat_speech_ready = True
                    View.mode_state_changed()
                return await self.chat_mode.submit(
                    prompt,
                    speak_response=speak_response,
                )

            profile = APPLICATION_PROFILES[self.application_type]
            View.show_status(f"Setting up {self.application_type.value}...")
            output = await self.startup.create_agents(profile, prompt)
            View.agents_are_running = False
            handler = self._setup_handlers[self.application_type]
            return await handler(
                output,
                profile,
                prompt,
                force_auto_run,
                speak_response,
            )
        except asyncio.CancelledError:
            return None
        except PromptValidationError as exc:
            View.agents_are_running = False
            self.pool.clear()
            self.planning_mode.reset()
            self.collaboration_mode.reset()
            self.chat_mode.reset()
            self.phase = ApplicationPhase.READY
            View.show_agent_output(f"Prompt setup error:\n{exc}")
            View.show_status("Waiting for corrected prompt.")
            return str(exc)
        except Exception as exc:
            View.agents_are_running = False
            self.pool.clear()
            self.planning_mode.reset()
            self.collaboration_mode.reset()
            self.chat_mode.reset()
            self.phase = ApplicationPhase.READY
            message = f"ERROR: {exc}"
            Globals.handleExcept(message)
            View.clear_prompt_actions()
            View.show_agent_output(message)
            return message
        finally:
            if self._active_task is current_task:
                if is_chat_turn and self.phase is ApplicationPhase.RUNNING:
                    self.phase = ApplicationPhase.CHAT
                View.agents_are_running = False
                View.mode_state_changed()
                self._active_task = None
            if self.pool.active_task is current_task:
                self.pool.active_task = None

    async def _configure_planning(
        self,
        output: BaseModel,
        profile: ApplicationProfile,
        _user_prompt: str,
        force_auto_run: bool,
        speak_response: bool,
    ) -> str | None:
        if not isinstance(output, Plan):
            raise TypeError("Planning startup did not return a Plan.")
        try:
            plan_text = self.planning_mode.prepare(output)
        except ValueError as exc:
            raise PromptValidationError(str(exc)) from exc
        if (
            not profile.requires_plan_approval
            or force_auto_run
            or View.get_auto_accept_plan()
        ):
            self.phase = ApplicationPhase.RUNNING
            View.show_running()
            return await self.run_plan(speak_response=speak_response)
        self.phase = ApplicationPhase.PLAN_REVIEW
        View.show_plan(plan_text)
        return None

    async def _configure_chat(
        self,
        output: BaseModel,
        _profile: ApplicationProfile,
        user_prompt: str,
        _force_auto_run: bool,
        _speak_response: bool,
    ) -> str:
        if not isinstance(output, AgentSpec):
            raise TypeError("Chat startup did not return an AgentSpec.")
        try:
            if re.fullmatch(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*", output.agent_name) is None:
                raise PromptValidationError(
                    "Chat agent name must be lowercase_snake_case."
                )
            unknown_tools = set(output.tool_names) - set(Tools.tool_dict)
            if unknown_tools:
                raise PromptValidationError(
                    "Chat setup returned unknown tools: "
                    + ", ".join(sorted(unknown_tools))
                )
            self.chat_mode.configure(output)
        except ValueError as exc:
            raise PromptValidationError(str(exc)) from exc
        self.phase = ApplicationPhase.CHAT
        result = await self.chat_mode.submit(
            user_prompt,
            speak_response=_speak_response,
        )
        self.chat_speech_ready = True
        View.mode_state_changed()
        return result

    async def _configure_collaboration(
        self,
        output: BaseModel,
        _profile: ApplicationProfile,
        _user_prompt: str,
        _force_auto_run: bool,
        speak_response: bool,
    ) -> str | None:
        if not isinstance(output, CollaborationSetup):
            raise TypeError(
                "Collaboration startup did not return a CollaborationSetup."
            )
        unknown_tools = {
            tool_name
            for participant in output.agents
            for tool_name in participant.tool_names
            if tool_name not in Tools.tool_dict
        }
        if output.capstone_agent is not None:
            unknown_tools.update(
                tool_name
                for tool_name in output.capstone_agent.tool_names
                if tool_name not in Tools.tool_dict
            )
        if unknown_tools:
            raise PromptValidationError(
                "Collaboration setup returned unknown tools: "
                + ", ".join(sorted(unknown_tools))
            )
        self.collaboration_mode.configure(output)
        self.phase = ApplicationPhase.RUNNING
        return await self.collaboration_mode.run(speak_response=speak_response)

    async def run_plan(self, *, speak_response: bool = True) -> str | None:
        task = asyncio.current_task()
        self._active_task = task
        self.pool.active_task = task
        self.phase = ApplicationPhase.RUNNING
        try:
            result = await self.planning_mode.run(
                speak_response=speak_response
            )
            if self.phase is ApplicationPhase.RUNNING:
                self.pool.clear()
                self.planning_mode.reset()
                self.phase = ApplicationPhase.READY
            return result
        finally:
            if self._active_task is task:
                self._active_task = None
                View.agents_are_running = False
                View.mode_state_changed()
            if self.pool.active_task is task:
                self.pool.active_task = None

    async def submit_prompt_and_await_reply(self, prompt: str) -> str:
        if not self.can_accept_speech_input():
            message = (
                "Speech input is available only in Chat mode after a text "
                "prompt has been submitted."
            )
            View.show_status(message)
            return message
        result = await self.submit_prompt(
            prompt,
            force_auto_run=self.application_type is ApplicationType.PLANNING,
            speak_response=False,
            prompt_source="speech",
        )
        if (
            result is None
            and self.application_type is ApplicationType.PLANNING
        ):
            return "The plan is ready for review in the Prompt tab."
        return result or "The application is ready for your next prompt."

    def stop_run(self, reason: str = "stopped by user.") -> None:
        self.phase = ApplicationPhase.STOPPING
        task = self._active_task
        if task is not None and task is not asyncio.current_task() and not task.done():
            task.cancel(reason)
        self.pool.cancel(reason)
        self.pool.clear()
        self.planning_mode.reset()
        self.collaboration_mode.reset()
        self.chat_mode.reset()
        self.chat_speech_ready = False
        self.phase = ApplicationPhase.READY
        View.agents_are_running = False
        View.clear_user_question()
        View.clear_prompt_actions()
        View.set_prompt("")
        View.show_status(f"Run stopped: {reason}")

    def _enter_chat_from_handoff(self, source: AgentInfo, context: str) -> None:
        self.chat_mode.configure_from_handoff(source, context)
        self.phase = ApplicationPhase.CHAT
        self.chat_speech_ready = False
        self.application_type = ApplicationType.CHAT
        View.set_prompt("")
        self._sync_type_to_view()
        View.mode_state_changed()
        View.show_chat_handoff()

    def can_accept_speech_input(self) -> bool:
        return (
            self.phase is ApplicationPhase.CHAT
            and self.chat_mode.agent_info is not None
            and self.chat_speech_ready
            and not View.agents_are_running
        )

    def can_speak_output(self) -> bool:
        if self.phase is ApplicationPhase.CHAT:
            return self.chat_mode.agent_info is not None
        return (
            self.application_type is ApplicationType.COLLABORATION
            and self.phase is ApplicationPhase.RUNNING
            and View.get_speak_collaboration()
        )

    def _sync_type_to_view(self) -> None:
        View.set_application_type(self.application_type.value)


def _append_report(file_name: str, markdown: str) -> bool:
    try:
        path = Path(file_name)
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if path.name in {"assistant_responses.md", "plan.md"}:
            markdown = f"**{timestamp}**\n\n{markdown}"
        with path.open("a+", encoding="utf-8") as report:
            report.seek(0, 2)
            report.write("\n\n" if report.tell() else "")
            report.write(markdown.rstrip() + "\n")
        return True
    except OSError as exc:
        View.show_status(f"ERROR: failed to append report '{file_name}': {exc}")
        return False
