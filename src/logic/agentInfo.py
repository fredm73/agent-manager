"""Records and lifecycle management for agents created in an application run."""

import asyncio
from dataclasses import dataclass
from enum import Enum, auto
from typing import Any

from pydantic import BaseModel
from pydantic_ai import Agent, ModelSettings, Tool

from logic.agent_spec import AgentSpec
from logic.modelConfig import ModelConfig
from logic.tools import Tools


class AgentStatus(Enum):
    CREATED = auto()
    RUNNING = auto()
    SUCCEEDED = auto()
    FAILED = auto()


class AgentRole(Enum):
    STARTUP = auto()
    WORKER = auto()
    CHAT = auto()
    MODERATOR = auto()


@dataclass(slots=True)
class AgentInfo:
    """Runtime information for one created agent; execution belongs to a mode."""

    spec: AgentSpec
    agent: Agent
    result: Any = None
    status: AgentStatus = AgentStatus.CREATED
    scheduled: bool = False
    role: AgentRole = AgentRole.WORKER

    @property
    def name(self) -> str:
        return self.spec.agent_name


class AgentPool:
    """Owns the agents and active task for one application run."""

    def __init__(self) -> None:
        self.agents: dict[str, AgentInfo] = {}
        self.active_task: asyncio.Task[Any] | None = None
        self.stop_requested: bool = False

    def create(
        self,
        spec: AgentSpec,
        *,
        role: AgentRole = AgentRole.WORKER,
        output_type: type[BaseModel] | None = None,
        tool_timeout: float | None = 30,
    ) -> AgentInfo:
        if self.stop_requested:
            raise RuntimeError("Cannot create an agent after the run has stopped.")
        if spec.agent_name in self.agents:
            raise ValueError(f"Agent '{spec.agent_name}' already exists.")

        model_name = ModelConfig.chat_model()
        spec.model_name = model_name
        tools: list[Tool] = []
        for name in spec.tool_names:
            try:
                tools.append(Tools.tool_dict[name])
            except KeyError as exc:
                raise ValueError(
                    f"Agent '{spec.agent_name}' requests unknown tool '{name}'."
                ) from exc

        agent_options = {
            "model": model_name,
            "tools": tools,
            "name": spec.agent_name,
            "system_prompt": spec.system_prompt or None,
            "model_settings": ModelSettings(timeout=60.0),
            "tool_timeout": tool_timeout,
        }
        if output_type is not None:
            agent_options["output_type"] = output_type

        agent = Agent(**agent_options)
        info = AgentInfo(spec=spec, agent=agent, role=role)
        self.agents[info.name] = info
        return info

    def cancel(self, reason: str = "stopped by user.") -> None:
        self.stop_requested = True
        task = self.active_task
        if task is not None and not task.done():
            task.cancel(reason)

    def clear(self) -> None:
        self.agents.clear()
        self.active_task = None
        self.stop_requested = False

    def get(self, name: str) -> AgentInfo:
        try:
            return self.agents[name]
        except KeyError as exc:
            raise KeyError(f"No agent named '{name}' exists in this run.") from exc
