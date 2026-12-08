"""
Guardrails example — runnable end to end.

Two things to notice as you read this:

1. Every guardrail function below takes a parameter called `_ctx` as its
   first argument. This is required by the SDK's calling convention — it
   always calls guardrail functions with three arguments. We haven't
   covered what context is yet, so for now just know it has to be there,
   and you can ignore it completely. That's why it's named with an
   underscore — it's a signal to yourself: "not used, don't worry about it."

2. All the REAL logic lives in separate plain functions
   (_check_escalation_phrases, _check_response_is_broken) that take
   normal, plain arguments — just a string in, a bool out. Nothing
   SDK-specific about them at all. The guardrail functions are just thin
   wrappers around that logic, to satisfy the SDK's required shape.
"""

import asyncio

from agents import (
    Agent,
    GuardrailFunctionOutput,
    InputGuardrailTripwireTriggered,
    OutputGuardrailTripwireTriggered,
    Runner,
    input_guardrail,
    output_guardrail,
)


# ---------------------------------------------------------------------------
# THE ACTUAL LOGIC — plain functions, no SDK involved at all.
# ---------------------------------------------------------------------------
def _check_escalation_phrases(text: str) -> bool:
    """Returns True if the text contains a phrase asking for a human."""
    phrases = ["talk to a human", "speak to a human", "real agent", "manager"]
    lower_text = text.lower()
    return any(phrase in lower_text for phrase in phrases)


def _check_response_is_broken(text: str) -> bool:
    """Returns True if the agent's response looks broken or leaked internals."""
    broken_markers = ["as an ai language model", "i am unable to", "[specialist]"]
    lower_text = text.lower()
    return any(marker in lower_text for marker in broken_markers)


# ---------------------------------------------------------------------------
# THE SDK WRAPPERS — required shape, but they just call the logic above.
# _ctx is unused on purpose. Ignore it for now.
# ---------------------------------------------------------------------------
@input_guardrail
async def escalation_check(_ctx, agent, input) -> GuardrailFunctionOutput:
    is_escalation = _check_escalation_phrases(str(input))
    return GuardrailFunctionOutput(
        output_info={"matched_escalation_phrase": is_escalation},
        tripwire_triggered=is_escalation,
    )


@output_guardrail
async def routing_bleed_check(_ctx, agent, output) -> GuardrailFunctionOutput:
    looks_broken = _check_response_is_broken(str(output))
    return GuardrailFunctionOutput(
        output_info={"looks_broken": looks_broken},
        tripwire_triggered=looks_broken,
    )


# ---------------------------------------------------------------------------
# THE AGENT — both guardrails wired in.
# ---------------------------------------------------------------------------
support_agent = Agent(
    name="Support Agent",
    instructions="You help customers with product and billing questions.",
    input_guardrails=[escalation_check],
    output_guardrails=[routing_bleed_check],
)


# ---------------------------------------------------------------------------
# THE HANDLER — same shape as any production entry point: run the agent,
# catch tripwires, decide what the customer actually sees.
# ---------------------------------------------------------------------------
async def handle_customer_message(text: str) -> str:
    try:
        result = await Runner.run(support_agent, text)
        return result.final_output
    except InputGuardrailTripwireTriggered:
        return "A team member will be with you shortly."
    except OutputGuardrailTripwireTriggered:
        return "Let me get a team member to help with that."


# ---------------------------------------------------------------------------
# TEST IT — three messages, three different guardrail outcomes.
# ---------------------------------------------------------------------------
async def main():
    test_messages = [
        "Can you tell me more about your refund policy?",
        "I want to talk to a human, this isn't working",
        "What's the price of the premium plan?",
    ]

    for message in test_messages:
        print("=" * 60)
        print(f"MESSAGE: {message}")
        reply = await handle_customer_message(message)
        print(f"REPLY:   {reply}")


if __name__ == "__main__":
    asyncio.run(main())