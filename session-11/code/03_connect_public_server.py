# Code Block 3 · Connecting to someone else's MCP server (Slide 12)
# Same MCPServerStdio client as 02_connect_own_server.py — but this time it's pointed at
# the official, pre-built filesystem server (@modelcontextprotocol/server-filesystem)
# instead of anything we wrote ourselves.
#
# "Connectors ARE MCP servers. Someone else already built and maintains them. You just use
# them." (Slide 12) The real Connectors in claude.ai (Notion, Gmail, Google Drive, ...) go
# through an OAuth flow in the claude.ai UI, which isn't something a standalone script can
# drive. This file demonstrates the same underlying idea with a server that needs zero auth:
# an official, community-maintained MCP server you point your agent at and get tools for
# free. Compare the diff against file 02 — the ONLY thing that changed is which command
# MCPServerStdio launches. The agent code doesn't know or care that this server is npm/JS
# instead of our own Python FastMCP server.
#
# ONE-TIME SETUP (Node.js required):
#   npm install -g @modelcontextprotocol/server-filesystem
# We install it globally rather than run it via `npx ... ` on every launch — npx re-resolves
# and re-fetches the package each time, which is slow and, on some machines/networks, flaky
# (partial/corrupted installs). A one-time global install is exactly what "someone else
# already built and maintains it" looks like in practice: install once, reuse forever.

import asyncio
from pathlib import Path
from agents import Agent, Runner
from agents.mcp import MCPServerStdio
from dotenv import load_dotenv

load_dotenv()  # reads OPENAI_API_KEY from the repo-root .env

# Point the filesystem server at this folder only — it can only see what you hand it.
ALLOWED_DIR = Path(__file__).parent


async def main():
    async with MCPServerStdio(
        name="Filesystem Server",
        params={
            # Windows note: npm-installed binaries are .cmd shell scripts — Python can't
            # exec them directly, so route through cmd.exe like any other launcher would.
            # On macOS/Linux this is just command="mcp-server-filesystem" with the same args.
            "command": "cmd",
            "args": ["/c", "mcp-server-filesystem", str(ALLOWED_DIR)],
        },
        client_session_timeout_seconds=15,
    ) as fs_server:
        # We wrote zero lines of server code, yet this still discovers real tools —
        # read_file, list_directory, search_files, etc. — over the same protocol.
        tools = await fs_server.list_tools()
        print("Discovered tools (from someone else's server):", [t.name for t in tools])

        agent = Agent(
            name="Repo Assistant",
            instructions=(
                f"You can read files in {ALLOWED_DIR}. Use the filesystem tools to answer "
                "questions about what's in this folder."
            ),
            model="gpt-4o-mini",
            mcp_servers=[fs_server],
        )

        result = await Runner.run(
            agent, "List the Python files in this folder and say what each one is for."
        )
        print("\n" + result.final_output)


if __name__ == "__main__":
    asyncio.run(main())

# WHAT TO NOTICE
#   - RAW MCP (file 01+02): you write the server, you own the schema, you maintain it.
#   - THIS FILE: zero server code, zero schema design — a maintained package we installed
#     once, and MCPServerStdio talked to it exactly like it talked to our own server.
#   - The agent-side code barely changed between files 02 and 03. That's the whole point of
#     a standard protocol (Slide 4): the HOST and CLIENT don't change per server, only the
#     command that starts it.
