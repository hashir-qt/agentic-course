# DevOps Incident Agent — Notes

## Test Scenarios (Session 3 project)

For each alert: which tools the agent called, in what order, the severity it assigned, and
whether you agree.

| # | Alert | Tools called (in order) | Severity | Agree? |
|---|-------|-------------------------|----------|--------|
| 1 | CRITICAL: auth-service health check failing. 0 healthy replicas. | check_service_status → get_recent_logs → create_incident → notify_team | P1 | _(fill in)_ |
| 2 | WARNING: payment-service latency above threshold (2400ms). | | | |
| 3 | INFO: search-service memory usage at 92%. | | | |
| 4 | CRITICAL: unknown-service is not responding. | | | |
| 5 | WARNING: notification-service deployment completed successfully. | check_service_status (then stopped) | none (no ticket) | _(fill in)_ |

Observed so far:
- **Scenario 1:** agent checked status, pulled logs (saw DB pool exhaustion), created a P1
  incident, and notified `#incidents-critical`. Reasoning: full outage, 0/3 replicas, user impact.
- **Scenario 5:** agent correctly recognized a successful deployment is NOT an incident and
  created no ticket. This is the "good agent" behavior the assignment calls out.

_Run scenarios 2, 3, 4 and fill in the rows above._

## Persistent Incident Memory write-up (Session 4 project)

**What did the summary keep / lose? Would an on-call engineer miss anything?**
_(2-3 sentences after running a long session past 15 messages)_

**How many LLM calls did caching save across the full test run?**
Each cache HIT saves one summarization call. In the cache test, calls 2 and 4 were REUSED
(0 LLM calls) vs calls 1 and 3 which REGENERATED (1 call each). In a real run, every alert
after message 15 that doesn't move the boundary is a saved call.

**At what conversation length would this matter for a real on-call channel?**
_(2-3 sentences — think tokens per call × calls per incident storm)_

## What was verified
- 5 tools (incl. stretch `escalate_to_human`); the agent chooses which to call.
- Incidents persist to `incidents.json` (survives restart).
- Conversation history persists to Postgres (`incident_conversation` / `incident_message`).
- Sliding window: summary kicks in once history passes 15 messages, keeps the recent 10.
- Summary caching: REUSED when the boundary hasn't moved, REGENERATED when it has;
  the summary is stored in one `incident_summary` row (updated in place, not duplicated).
- `GET /stats/{session_id}` reports message count, estimated tokens, and summarizations.

## Stretch goals status
- [x] 5th tool `escalate_to_human`
- [x] Tool-less summarizer agent (separate from the incident agent)
- [x] `DELETE /summaries/{session_id}` to invalidate the cache
- [ ] `output_type` structured final response (severity/summary/actions/reasoning)
- [ ] Swap to Gemini via RunConfig and compare severity judgments
- [ ] `team_preferences` table loaded into the system prompt
- [ ] Track real token usage from the OpenAI response vs the word-count estimate
