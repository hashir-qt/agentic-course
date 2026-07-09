# The agent + context-window management.
# The agent itself is unchanged from Session 2/3 — it never knows about the database.
# This module also owns the sliding-window + summarization logic (deck slide 13).

from agents import Agent, Runner                   # SDK: Agent = definition, Runner = the loop
from models import Message                          # type hint for the DB rows we compress

agent = Agent(                                     # the same helpful assistant from earlier sessions
    name="Assistant",
    instructions="You are a helpful assistant. Be concise.",
)

MAX_HISTORY = 10                                    # keep this many recent messages verbatim


async def get_managed_history(messages: list[Message]) -> tuple[list[dict], bool]:
    """Sliding window: keep the last MAX_HISTORY messages; summarize everything older.
    Returns (history_for_agent, did_summarize)."""
    history = [{"role": m.role, "content": m.content} for m in messages]
    if len(history) <= MAX_HISTORY:                # short enough — send it all, no summary needed
        return history, False

    old = history[:-MAX_HISTORY]                    # the older messages to compress
    recent = history[-MAX_HISTORY:]                 # the recent messages to keep verbatim

    summary_prompt = "Summarize in 3-5 bullet points:\n"  # ask the agent to compress the old messages
    for msg in old:
        summary_prompt += f"{msg['role']}: {msg['content']}\n"
    summary = await Runner.run(agent, summary_prompt)     # one extra LLM call, saves tokens on every future call

    managed = [{"role": "user", "content": f"[Summary]: {summary.final_output}"}] + recent
    return managed, True
