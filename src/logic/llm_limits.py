"""Central, easy-to-adjust limits for model and web-tool usage."""

# Maximum extracted webpage text returned to an agent, in characters.
MAX_FETCHED_PAGE_CHARACTERS = 15_000

# Maximum agents allowed to make model requests concurrently during one plan.
MAX_CONCURRENT_AGENTS = 12

# Per-agent limits apply to each Agent.run call, including capstone chat turns.
MAX_AGENT_MODEL_REQUESTS = 10
MAX_AGENT_TOOL_CALLS = 26
MAX_AGENT_INPUT_TOKENS = 100_000
MAX_AGENT_INPUT_TOKENS_PER_REQUEST = 30_000
MAX_AGENT_OUTPUT_TOKENS = 16_000
MAX_AGENT_TOTAL_TOKENS = 116_000

# Reject over-limit prompts before sending them when the selected provider
# supports server-side token counting. Disable for custom providers that do not.
COUNT_INPUT_TOKENS_BEFORE_REQUEST = True
