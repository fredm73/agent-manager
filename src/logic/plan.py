"""Typed agent plans and validation for dependency graphs."""

import re
from enum import Enum

from pydantic import BaseModel, model_validator

from logic.agent_spec import AgentSpec


class Plan(BaseModel):
    """A complete, validated plan of agents to create and execute."""
    class Type(str, Enum):
        HIERARCHY = "Hierarchy"
        FLAT = "Flat"

    type: Type = Type.HIERARCHY
    agents: list[AgentSpec]

    @model_validator(mode="after")
    def validate_structure(self) -> "Plan":
        if not self.agents:
            raise ValueError("A plan must contain at least one agent.")

        errors: list[str] = []
        by_name: dict[str, AgentSpec] = {}
        for agent in self.agents:
            if agent.agent_name in by_name:
                errors.append(f"Duplicate agent name '{agent.agent_name}'.")
            else:
                by_name[agent.agent_name] = agent

            if re.fullmatch(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*", agent.agent_name) is None:
                errors.append(
                    f"Agent name '{agent.agent_name}' must be lowercase_snake_case."
                )
            if len(agent.depends_on) != len(set(agent.depends_on)):
                errors.append(
                    f"Agent '{agent.agent_name}' lists a dependency more than once."
                )

        capstones = [agent for agent in self.agents if agent.capstone]
        if len(capstones) != 1:
            errors.append(
                f"A plan must contain exactly one capstone agent; found {len(capstones)}."
            )

        dependents: dict[str, set[str]] = {name: set() for name in by_name}
        for agent in self.agents:
            for dependency in agent.depends_on:
                if dependency not in by_name:
                    errors.append(
                        f"Agent '{agent.agent_name}' depends on unknown agent "
                        f"'{dependency}'."
                    )
                    continue
                if dependency == agent.agent_name:
                    errors.append(f"Agent '{agent.agent_name}' cannot depend on itself.")
                dependents[dependency].add(agent.agent_name)

        if capstones:
            capstone_name = capstones[0].agent_name
            for agent in self.agents:
                if agent.agent_name != capstone_name and capstone_name in agent.depends_on:
                    errors.append(
                        f"Capstone agent '{capstone_name}' cannot be a dependency of "
                        f"'{agent.agent_name}'."
                    )

        for agent in self.agents:
            if not agent.capstone and not dependents[agent.agent_name]:
                errors.append(
                    f"Agent '{agent.agent_name}' is not a capstone and is not used "
                    "as a dependency."
                )

        if not errors:
            completed: set[str] = set()
            remaining = list(self.agents)
            while remaining:
                ready = [
                    agent
                    for agent in remaining
                    if set(agent.depends_on).issubset(completed)
                ]
                if not ready:
                    errors.append("The plan contains a dependency cycle.")
                    break
                for agent in ready:
                    completed.add(agent.agent_name)
                    remaining.remove(agent)

            if capstones and remaining and capstones[0] not in remaining:
                errors.append(
                    f"Capstone agent '{capstones[0].agent_name}' must run after "
                    "all other agents."
                )

        if errors:
            raise ValueError("Invalid plan:\n- " + "\n- ".join(errors))
        return self

    @property
    def execution_order(self) -> list[AgentSpec]:
        """Return agents in stable topological order."""
        completed: set[str] = set()
        remaining = list(self.agents)
        ordered: list[AgentSpec] = []

        while remaining:
            ready = [
                agent
                for agent in remaining
                if set(agent.depends_on).issubset(completed)
            ]
            for agent in ready:
                ordered.append(agent)
                completed.add(agent.agent_name)
                remaining.remove(agent)

        return ordered

    def validate_tools(self, available_tool_names: set[str]) -> None:
        """Reject tool references not permitted for worker agents."""
        unknown = sorted(
            {
                tool_name
                for agent in self.agents
                for tool_name in agent.tool_names
                if tool_name not in available_tool_names
            }
        )
        if unknown:
            raise ValueError(
                "Invalid plan: unknown or unavailable tool(s): "
                + ", ".join(unknown)
                + "."
            )

    def to_display_text(self) -> str:
        """Serialize the plan in execution order for the plan review UI."""
        return "".join(
            agent.model_dump_json(indent=2) + "\n"
            for agent in self.execution_order
        )
