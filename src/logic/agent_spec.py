# agent_spec.py
# Extracted from agentInfo.py so that tools.py can import AgentSpec
# without creating a circular dependency on AgentInfo.

from pydantic import BaseModel, Field

class AgentSpec(BaseModel):
    agent_name: str = Field(description='unique name of the agent')
    system_prompt: str = Field(
        description='persistent instructions for this agent',
        default="",
    )
    depends_on: list[str] = Field(
        description='list of agent names whose outputs this agent depends on',
        default_factory=list,
    )
    tool_names: list[str] = Field(
        description='list of tool names available to this agent',
        default_factory=list,
    )
    model_name: str | None = Field(description='The name of the model to use', default=None)
    user_prompt: str = Field(
        description='The prompt to be submitted to the model to accomplish its task',
        default="",
    )
    capstone: bool = Field(
        description=(
            'Marks the last agent to be created for a task. '
            'It will aggregate the results of previous agents to produce a final answer.'
        ),
        default=False,
    )
