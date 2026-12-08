# Code Block 3 · Comparison — Handoffs vs Agent-as-Tool, side by side (Slide 5)
# Same two specialists, same customer message, run two different ways (see files 01 and 02
# for each pattern on its own). Watch who ends up owning the final reply
# (result.last_agent) — that's the entire difference between the two.
#
# HANDOFFS: a triage agent routes the conversation away. The specialist becomes the active
#   agent and responds directly. Best when you want the specialist's voice in the final
#   answer, or to swap instructions wholesale without a manager narrating the result.
#
# AGENT-AS-TOOL: a manager agent calls the specialist through .as_tool(), gets a result back
#   like any tool call, and keeps writing the final answer itself. Best when you want one
#   agent to own the final answer, combine multiple specialists, or enforce shared guardrails
#   in one place. THIS IS OUR DEFAULT — straight from the SDK docs: "Use agents as tools when
#   a specialist should help with a bounded subtask but should not take over the user-facing
#   conversation." That's almost every case in our incident agent.

import asyncio
from agents import Agent, Runner, function_tool, enable_verbose_stdout_logging
from dotenv import load_dotenv

load_dotenv()  # reads OPENAI_API_KEY from the repo-root .env
# enable_verbose_stdout_logging()

@function_tool
def check_account_balance(account_id: str) -> str:
    """Look up how much a customer was charged and their current balance."""
    return f"Account {account_id}: last charge $49.00 on Jul 20, balance due $0.00."


@function_tool
def restart_diagnostic() -> str:
    """Run a remote diagnostic to check if the customer's device is online."""
    return "Diagnostic: device last seen online 2 hours ago, sync service responding slowly."


billing_agent = Agent(
    name="Billing Agent",
    handoff_description="Handles billing questions, charges, and refund eligibility.",
    instructions=(
        "You are a billing specialist. Use check_account_balance to answer questions about "
        "charges and balances. Be precise about dollar amounts."
    ),
    model="gpt-4o-mini",
    tools=[check_account_balance],
)

technical_agent = Agent(
    name="Technical Agent",
    handoff_description="Handles sync issues, connectivity, and device troubleshooting.",
    instructions=(
        "You are a technical support specialist. Use restart_diagnostic to check device "
        "status before suggesting a fix. Be step-by-step and concrete."
    ),
    model="gpt-4o-mini",
    tools=[restart_diagnostic],
)

CUSTOMER_MESSAGE = "My app hasn't synced in hours — is something wrong on your end?"


# ------------------------------------------------------------------------------------------
# PART A · HANDOFFS — control passes away. The specialist answers directly.
# ------------------------------------------------------------------------------------------
triage_agent_handoffs = Agent(
    name="Triage Agent",
    instructions=(
        "Determine whether this is a billing or technical issue and hand off to the right "
        "specialist. Don't try to answer it yourself."
    ),
    model="gpt-4o-mini",
    # Passing raw Agent objects here is shorthand for handoff(agent) with defaults.
    # The SDK exposes each one to the model as a callable tool named e.g. "transfer_to_technical_agent".
    handoffs=[billing_agent, technical_agent],
)


# ------------------------------------------------------------------------------------------
# PART B · AGENT-AS-TOOL — control stays with the manager. It synthesizes the reply.
# ------------------------------------------------------------------------------------------
manager_agent_as_tool = Agent(
    name="Manager Agent",
    instructions=(
        "You are the single point of contact for the customer. Use the billing and "
        "technical tools to investigate, then write ONE reply yourself that addresses the "
        "customer directly. Never say 'the technical team says' — just answer as yourself."
    ),
    model="gpt-4o-mini",
    tools=[
        billing_agent.as_tool(
            tool_name="consult_billing",
            tool_description="Ask the billing specialist about charges or balance.",
        ),
        technical_agent.as_tool(
            tool_name="consult_technical",
            tool_description="Ask the technical specialist to run diagnostics on sync/connectivity issues.",
        ),
    ],
)


async def main():
    print("=" * 70)
    print("PART A · HANDOFFS")
    print("=" * 70)
    result_a = await Runner.run(triage_agent_handoffs, CUSTOMER_MESSAGE)
    print(result_a.final_output)
    print(f"\n-> last_agent = {result_a.last_agent.name}  (control moved to the specialist)")

    print("\n" + "=" * 70)
    print("PART B · AGENT-AS-TOOL")
    print("=" * 70)
    result_b = await Runner.run(manager_agent_as_tool, CUSTOMER_MESSAGE)
    print(result_b.final_output)
    print(f"\n-> last_agent = {result_b.last_agent.name}  (manager kept control the whole time)")


if __name__ == "__main__":
    asyncio.run(main())

# WHAT TO NOTICE
#   - Part A: result_a.last_agent is "Technical Agent" — the triage agent handed the whole
#     conversation off, and the specialist's own voice/instructions produced the final reply.
#   - Part B: result_b.last_agent is "Manager Agent" — even though it called
#     consult_technical (and possibly consult_billing) under the hood, IT wrote the final
#     message. The customer never "meets" the technical agent directly.
#   - Neither is "more correct." Handoffs are right when the specialist's own voice/policy
#     SHOULD be what the user sees (e.g. a legal disclaimer agent). Agent-as-tool is right
#     when one consistent voice and one set of guardrails should own every reply — which is
#     why it's our default, and why it's the shape we'll use for the incident agent.
