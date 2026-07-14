# The agents. Two of them:
#   incident_agent  — the first responder, with all the tools.
#   summarizer_agent — a tool-less agent used ONLY to compress old history (Part 2 stretch:
#                      don't load tool definitions into a call that's just doing text compression).

from agents import Agent
from tools import (
    check_service_status,
    get_recent_logs,
    create_incident,
    notify_team,
    escalate_to_human,
)

# The system prompt gives the agent its role and a reasoning framework — but does NOT
# hardcode the decision logic. The agent reasons about severity and channel itself.
INCIDENT_INSTRUCTIONS = """You are a DevOps incident first-responder agent.

When you receive an alert:
1. Check the service status to understand the current state.
2. Pull recent logs to understand the root cause.
3. Assess severity based on what you found:
   - P1: service fully down, users impacted
   - P2: service degraded, partial user impact
   - P3: warning signs, no immediate user impact
   - P4: informational, no action needed
4. Create an incident ticket with your assessment — UNLESS the alert is clearly not an
   incident (e.g. a successful deployment). Do not create tickets for non-incidents.
5. Notify the appropriate team channel:
   - P1/P2 -> #incidents-critical
   - P3/P4 -> #incidents-general
6. If you cannot confidently assess the alert (e.g. an unknown service with no data),
   use escalate_to_human instead of guessing.

Be concise. Think step by step. Always explain your severity reasoning."""

incident_agent = Agent(
    name="IncidentFirstResponder",
    instructions=INCIDENT_INSTRUCTIONS,
    tools=[check_service_status, get_recent_logs, create_incident, notify_team, escalate_to_human],
)

# Tool-less: this agent just turns a blob of old messages into 3-5 bullet points.
summarizer_agent = Agent(
    name="Summarizer",
    instructions=(
        "You compress conversation history into 3-5 concise bullet points. "
        "Keep incident IDs, service names, and severities. Output only the summary."
    ),
)
