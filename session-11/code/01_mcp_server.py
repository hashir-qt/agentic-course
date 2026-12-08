# Code Block 1 · Building a real MCP server (Slides 7, 8, 9)
# Every MCP server exposes three primitives. Most tutorials only show Tools — this one
# builds all three, in the same billing/technical domain from session-8, so you can see it's
# the SAME check_account_balance tool you already wrote with @function_tool. It's just
# wearing an MCP name tag now, which is what makes it callable by ANY MCP-compatible agent,
# not just the one you built it for (Slide 13).
#
# This file does nothing on its own except sit and wait on stdin/stdout — that's the "stdio
# transport" MCP uses for local servers (Slide 6). You run it by pointing something else at
# it:
#   - MCP Inspector (manual, no agent involved — the deck shorthands this as
#     "mcp-inspector <command>"; the real package is @modelcontextprotocol/inspector).
#     Install the v1 line once — v2 needs Node >=20.19/22.12, and the bare package name
#     can resolve to a stale broken cache; v1-latest is the reliable one:
#       npm install -g @modelcontextprotocol/inspector@v1-latest
#       mcp-inspector uv run python session-11/code/01_mcp_server.py
#   - Your own agent (02_connect_own_server.py in this folder) via MCPServerStdio.
#
# Don't run this file directly and expect output — a stdio server sitting in a bare terminal
# just looks like it hangs. That's correct. It's waiting for a client to speak JSON-RPC to it.

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("support-server")


# ------------------------------------------------------------------------------------------
# PRIMITIVE 1 · TOOL (Slide 8) — the one you already know.
# @mcp.tool() is the MCP equivalent of @function_tool: the docstring becomes the
# description the model sees, and the type hints become the inputSchema, same as before.
# ------------------------------------------------------------------------------------------
@mcp.tool()
def check_account_balance(account_id: str) -> str:
    """Look up how much a customer was charged and their current balance."""
    return f"Account {account_id}: last charge $49.00 on Jul 20, balance due $0.00."


# ------------------------------------------------------------------------------------------
# PRIMITIVE 2 · RESOURCE (Slide 9) — read-only data, no tool call needed to fetch it.
# The host can list resources and read their contents directly, the same way it would list
# files. This is what your Sessions 5-6 pgvector knowledge base could become: browsable
# without the model deciding to "call a tool" first.
# ------------------------------------------------------------------------------------------
@mcp.resource("support://faq")
def support_faq() -> str:
    """Frequently asked billing and sync questions."""
    return (
        "Q: Why was I charged $49.00?\n"
        "A: That's the monthly Pro plan renewal, billed on the 20th of each month.\n\n"
        "Q: My app says 'sync failed' — what do I do first?\n"
        "A: Check your internet connection, then restart the app before contacting support."
    )


# ------------------------------------------------------------------------------------------
# PRIMITIVE 3 · PROMPT (Slide 9) — a pre-written instruction template the server ships,
# so the host doesn't write this prompt from scratch every time. This is what your incident
# agent's severity-reasoning instructions could become: shipped WITH the server, not buried
# in your Python.
# ------------------------------------------------------------------------------------------
@mcp.prompt()
def billing_escalation(account_id: str, issue: str) -> str:
    """Generate a structured escalation note for a billing issue that needs a human."""
    return (
        f"Draft an internal escalation note for account {account_id}.\n"
        f"Issue reported by the customer: {issue}\n\n"
        "Include: (1) a one-line summary, (2) what was already checked via "
        "check_account_balance, (3) the recommended next action for the human agent."
    )


if __name__ == "__main__":
    mcp.run()  # stdio transport by default — see the header for how to actually talk to it
