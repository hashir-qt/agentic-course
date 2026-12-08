"""
Freelance Lead Screener — Session 8 Part 2 build.

Demonstrates handoffs vs agent-as-tool vs a plain deterministic tool,
all in one orchestrator, routing real inbound inquiry text.
"""

import os
import asyncio
from datetime import datetime
from agents import Agent, Runner, function_tool


# ---------------------------------------------------------------------------
# Deterministic tool — no reasoning needed, just an action + a log entry.
# This is the "just do" side of Session 8's test.
# ---------------------------------------------------------------------------
@function_tool
def log_lead(name: str, status: str) -> str:
    """Logs a lead's contact name and status (e.g. 'spam', 'qualified',
    'unclear') to a simple text log for later review."""
    with open("leads_log.txt", "a") as f:
        f.write(f"{datetime.now().isoformat()} | {name} | {status}\n")
    return f"Lead logged: {name} ({status})"


# ---------------------------------------------------------------------------
# Scope Estimator Agent — used AS A TOOL. The orchestrator stays in control
# and writes the final reply itself, using this agent's output as input.
# ---------------------------------------------------------------------------
scope_estimator_agent = Agent(
    name="Scope Estimator Agent",
    instructions=(
        "You estimate rough project scope from a vague or underspecified "
        "client inquiry. Given the inquiry, respond with: an estimated hour "
        "range, and a short list of what's unclear that would need "
        "clarifying before a real estimate is possible. Be concise, "
        "3 to 4 sentences maximum."
    ),
)


# ---------------------------------------------------------------------------
# Proposal Draft Agent — used via a real HANDOFF. Once triage routes here,
# this agent owns the entire reply and writes it directly. The orchestrator
# never sees or edits what it produces.
# ---------------------------------------------------------------------------
proposal_draft_agent = Agent(
    name="Proposal Draft Agent",
    instructions=(
        "You write professional freelance project proposals. Given a "
        "clear, well-scoped client inquiry, write a complete proposal "
        "reply including: a brief acknowledgment of their need, a "
        "suggested approach, a rough timeline, and a note that a detailed "
        "quote will follow. Keep tone confident, professional, and "
        "concise. Format the output as clean Markdown suitable for "
        "saving directly to a file."
    ),
)


# ---------------------------------------------------------------------------
# Lead Screener Agent — the orchestrator. Routes to one of three paths:
#   1. Clear + serious inquiry  -> HANDOFF to Proposal Draft Agent
#   2. Vague/underspecified     -> calls Scope Estimator AS A TOOL, then
#                                   screener writes the reply itself
#   3. Spam/junk                -> calls log_lead directly, no LLM judgment
#                                   needed beyond the initial classification
# ---------------------------------------------------------------------------
lead_screener = Agent(
    name="Lead Screener Agent",
    instructions=(
        "You are the first point of contact for inbound freelance client "
        "inquiries. Decide how to handle each inquiry:\n\n"
        "1. If the inquiry is clear, serious, and reasonably well-scoped "
        "(a real project, real budget or timeline hints, genuine intent) "
        "— hand off to the Proposal Draft Agent immediately.\n\n"
        "2. If the inquiry is vague or underspecified (unclear what they "
        "want, no scope details) — call the scope estimation tool to get "
        "a rough hour estimate and list of unclear points, then write a "
        "reply YOURSELF asking clarifying questions based on what the "
        "tool told you.\n\n"
        "3. If the inquiry is obvious spam, a scam, or unrelated junk — "
        "call log_lead with the sender's name (or 'unknown' if not given) "
        "and status 'spam', then reply with nothing more than a short "
        "acknowledgment that no action is needed.\n\n"
        "Do not hand off for vague or spam inquiries. Only hand off for "
        "clear, serious inquiries."
    ),
    handoffs=[proposal_draft_agent],
    tools=[
        scope_estimator_agent.as_tool(
            tool_name="estimate_scope",
            tool_description=(
                "Get a rough hour estimate and list of unclear points for "
                "a vague or underspecified client inquiry."
            ),
        ),
        log_lead,
    ],
)


# ---------------------------------------------------------------------------
# Save the proposal to a file, only when the Proposal Draft Agent actually
# handled the request. This is the concrete payoff of checking
# result.last_agent.name — it drives real downstream behavior, not just
# a debug print.
# ---------------------------------------------------------------------------
async def save_proposal_if_applicable(result, inquiry_text: str) -> None:
    if result.last_agent.name == "Proposal Draft Agent":
        os.makedirs("proposals", exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"proposals/proposal_{timestamp}.md"
        with open(filename, "w") as f:
            f.write(f"<!-- Original inquiry: {inquiry_text} -->\n\n")
            f.write(result.final_output)
        print(f"[SAVED] Proposal written to {filename}")
    else:
        print(f"[NO FILE] Handled by: {result.last_agent.name}")


# ---------------------------------------------------------------------------
# Test scenarios — one per routing path.
# ---------------------------------------------------------------------------
async def main():
    test_inquiries = [
        "Hi, we need our Next.js e-commerce site rebuilt, budget's "
        "around $8k, want to start next month.",

        "hey I have an idea for an app, not totally sure what it "
        "needs, can you help?",

        "congratulations you have won a prize claim now",
    ]

    for inquiry in test_inquiries:
        print("=" * 70)
        print(f"INQUIRY: {inquiry}")
        result = await Runner.run(lead_screener, input=inquiry)
        print(f"HANDLED BY: {result.last_agent.name}")
        print(f"REPLY:\n{result.final_output}\n")
        await save_proposal_if_applicable(result, inquiry)


if __name__ == "__main__":
    asyncio.run(main())