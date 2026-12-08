# Code Block 1 · Handoffs (Slide 5)
# A triage agent routes the conversation AWAY to a specialist. That specialist becomes the
# active agent and answers the user directly — the triage agent never sees the reply.
#
# Best when: you want the specialist's own voice/instructions to be what the user sees,
# want to keep each agent's prompt focused, or want to swap instructions wholesale without
# a manager narrating the result on top.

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
    # handoff_description is what the triage agent's model sees when deciding whether to
    # hand off here — it becomes part of the auto-generated "transfer_to_billing_agent" tool.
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

triage_agent = Agent(
    name="Triage Agent",
    instructions=(
        "Determine whether this is a billing or technical issue and hand off to the right "
        "specialist immediately. Don't try to answer it yourself."
    ),
    model="gpt-4o-mini",
    # Passing raw Agent objects here is shorthand for handoff(agent) with defaults. The SDK
    # exposes each one to the model as a callable tool, e.g. "transfer_to_technical_agent".
    handoffs=[billing_agent, technical_agent],
)


async def main():
    result = await Runner.run(
        triage_agent,
        "My app hasn't synced in hours — is something wrong on your end?",
    )
    print(result.final_output)

    # Proof control actually moved: last_agent is the specialist, not the triage agent.
    print(f"\n-> last_agent = {result.last_agent.name}")


if __name__ == "__main__":
    asyncio.run(main())

# WHAT TO NOTICE
#   - triage_agent never writes the reply the customer sees. It just decides who should.
#   - result.last_agent ends up being "Technical Agent" — the conversation was handed off,
#     and the specialist's own instructions produced the final message from that point on.
#   - Compare to 02_agent_as_tool.py, where the calling agent keeps control and the
#     specialist's result comes back as data, not as the final response.
