# Code Block 2 · Connecting an agent to your own MCP server (Slides 6, 13)
# This is "raw MCP" from the Connectors-vs-raw-MCP slide: you wrote the server
# (01_mcp_server.py), you configure it, you connect it. Nobody pre-built this for you.
#
# The Agents SDK plays the HOST role. MCPServerStdio is the CLIENT — it launches
# 01_mcp_server.py as a subprocess and speaks the MCP protocol to it over stdin/stdout
# (Slide 6's "local server" case). The agent below never calls check_account_balance
# directly in Python — it discovers it at runtime, the same way it would discover a tool
# from a server it had never seen before.

import asyncio
from pathlib import Path
from agents import Agent, Runner
from agents.mcp import MCPServerStdio
from dotenv import load_dotenv

load_dotenv()  # reads OPENAI_API_KEY from the repo-root .env

SERVER_SCRIPT = Path(__file__).parent / "01_mcp_server.py"


async def main():
    async with MCPServerStdio(
        name="Support Server",
        params={"command": "uv", "args": ["run", "python", str(SERVER_SCRIPT)]},
    ) as support_server:
        # Prove discovery actually happened — nothing here was hand-registered.
        tools = await support_server.list_tools()
        print("Discovered tools:", [t.name for t in tools])

        agent = Agent(
            name="Support Agent",
            instructions=(
                "You help customers with billing questions. Use the tools available to you "
                "to look up real account data before answering."
            ),
            model="gpt-4o-mini",
            # No @function_tool anywhere — the agent's tools ARE the MCP server's tools.
            mcp_servers=[support_server],
        )

        result = await Runner.run(agent, "What's the balance on account ACC-42?")
        print("\n" + result.final_output)


if __name__ == "__main__":
    asyncio.run(main())

# WHAT TO NOTICE
#   - list_tools() returns check_account_balance without a single @function_tool in this
#     file — it came from the MCP server's schema, discovered over the wire.
#   - The Resource and Prompt from 01_mcp_server.py aren't wired into this agent's tools list
#     (Agent.mcp_servers exposes Tools by design) — but they're reachable the same way the
#     verify script in this session did: session.read_resource(...) / session.get_prompt(...).
#     That split is deliberate: Tools are for the MODEL to call, Resources/Prompts are for
#     the HOST to pull in as context or instructions before the model even runs.
#   - Same job as @function_tool (Slide 13), but this tool now works for ANY MCP-compatible
#     agent that points MCPServerStdio at 01_mcp_server.py — not just this file.
