# Code Block 2 · The Orchestrator Pattern — Agent.as_tool() (Slide 4 + Slide 6)
# Straight from the official SDK docs example, expanded slightly (3 languages instead of 2,
# plus a peek at what's actually happening under the hood).
#
# The shape: ORCHESTRATOR -> [Sub-agent A as tool] [Sub-agent B as tool] [Sub-agent C as tool]
# The orchestrator calls each sub-agent like a tool call, gets a result back, decides what's
# next, and synthesizes the final answer ITSELF. It never loses control of the conversation.

import asyncio
from agents import Agent, Runner, enable_verbose_stdout_logging
from dotenv import load_dotenv

load_dotenv()  # reads OPENAI_API_KEY from the repo-root .env
# enable_verbose_stdout_logging()

spanish_agent = Agent(
    name="Spanish agent",
    instructions="You translate the user's message to Spanish",
    model="gpt-4o-mini",
)

french_agent = Agent(
    name="French agent",
    instructions="You translate the user's message to French",
    model="gpt-4o-mini",
)

german_agent = Agent(
    name="German agent",
    instructions="You translate the user's message to German",
    model="gpt-4o-mini",
)

orchestrator_agent = Agent(
    name="orchestrator_agent",
    instructions=(
        "You are a translation agent. You use the tools given to you to translate. "
        "If asked for multiple translations, you call the relevant tools. "
        "Never translate anything yourself — always delegate to the right tool, "
        "then present the results together."
    ),
    model="gpt-4o-mini",
    tools=[
        # .as_tool() turns a whole Agent into something callable exactly like @function_tool.
        # tool_name/tool_description are what the ORCHESTRATOR's model sees when deciding
        # which tool to call — write them like any other tool description.
        spanish_agent.as_tool(
            tool_name="translate_to_spanish",
            tool_description="Translate the user's message to Spanish",
        ),
        french_agent.as_tool(
            tool_name="translate_to_french",
            tool_description="Translate the user's message to French",
        ),
        german_agent.as_tool(
            tool_name="translate_to_german",
            tool_description="Translate the user's message to German",
        ),
    ],
)


async def main():
    result = await Runner.run(
        orchestrator_agent,
        input="Say 'Hello, how are you?' in Spanish and German.",
    )
    print("FINAL OUTPUT:\n", result.final_output)

    # Proof the orchestrator kept control: last_agent is still the orchestrator, not
    # spanish_agent or german_agent, even though it delegated the actual translation work.
    print("\nLAST AGENT (who owns the final answer):", result.last_agent.name)

    # new_items shows the individual steps — you'll see tool calls to translate_to_spanish
    # and translate_to_german, and NOT translate_to_french, because it wasn't asked for.
    tool_calls = [item for item in result.new_items if item.type == "tool_call_item"]
    print(f"Sub-agent tool calls made: {len(tool_calls)}")


if __name__ == "__main__":
    asyncio.run(main())

# WHAT'S HAPPENING
#   - orchestrator_agent is the manager. It never translates anything itself.
#   - spanish_agent.as_tool(...) turns a whole agent into something callable exactly like
#     a function_tool — the orchestrator's model just sees another tool in its list.
#   - Asked for Spanish AND German, the orchestrator calls both tools (French is skipped,
#     since it wasn't requested) and combines the results itself in its own final message.
#   - Compare to 01_recap: there, one agent did everything itself. Here, three focused
#     agents each do one job, and a fourth agent orchestrates. Nobody's system prompt has
#     to know how to do all three languages.
