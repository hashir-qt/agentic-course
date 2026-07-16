# Project Spec: Kubernetes Incident Response Agent

**Session 6 Capstone** · RAG-grounded detection, reasoning, and Teams notification

---

## The Problem

Right now, when one of your microservices has a problem, you find out by logging in and manually searching through logs. There's no proactive signal. You have to already suspect something is wrong before you go looking for confirmation.

Your services run on Kubernetes. Kubernetes already tracks the exact signals that matter: pod crashes, restart loops, failed health probes, resource exhaustion. That data exists right now, live, in your cluster. It's just not reaching you anywhere except when you go looking for it.

**The project:** an agent that watches your cluster, notices problems as they happen, reasons about what they mean using your own runbooks and incident history, and posts a clear, actionable message directly into a Microsoft Teams channel. No more logging in to check. The information comes to you.

---

## Why This Isn't Just an Alert Forwarder

A basic version of this would just forward raw Kubernetes events into Teams: "payment-service pod crashed." That's better than nothing, but it's not much smarter than what monitoring tools already do.

The agent version reasons before it notifies. It pulls relevant runbook knowledge (RAG, from Sessions 5-6) and recent logs, decides severity itself, and writes a message a human would actually want to read. The difference in practice:

| Without reasoning | With the agent |
|---|---|
| "payment-service is crash-looping." | "payment-service is crash-looping. This matches a known memory leak in v2.3 (see runbook). Restarting the pod. Escalating if it recurs within 10 minutes." |
| No severity. No context. No next step. | Severity assessed from real logs + institutional history. Clear next step stated. |

---

## Architecture Overview

Five components, most of which you've already built in earlier sessions. This project wires them together against a real cluster instead of mock data.

| Component | Role | Status |
|---|---|---|
| Kubernetes watcher | Polls the cluster for pod problems (crash loops, restarts, failed probes) | New |
| Incident agent | Reasons about severity using logs + retrieved runbook knowledge | Have it (Sessions 3-4) |
| Knowledge base (pgvector) | Runbooks, postmortems, escalation policies for your actual services | Have the pattern (Sessions 5-6) |
| Postgres persistence | Conversation history + incident records survive restarts | Have it (Session 4) |
| Teams notifier | Posts a formatted Adaptive Card to a Teams channel | New |

### The flow, end to end

- Kubernetes watcher polls pod status every 30-60 seconds.
- It detects a problem: `CrashLoopBackOff`, `OOMKilled`, restart count spike, or failed readiness/liveness probe.
- It calls the incident agent with the raw event (service name, what k8s reported, timestamp).
- The agent pulls recent logs for that pod (kubectl logs equivalent via the API).
- The agent calls `search_knowledge_base(...)` to retrieve any relevant runbook or past incident for this service and failure type.
- The agent reasons about severity using the live signal + retrieved knowledge, same pattern as your existing incident agent.
- The agent creates an incident record in Postgres (same as today, JSON or DB, your choice).
- The agent formats a Teams Adaptive Card and posts it to the webhook.
- You see it in Teams. No login required.

---

## Core Features (v1)

- Continuous polling of pod status across one or more namespaces.
- Detection of: `CrashLoopBackOff`, `OOMKilled`, `ImagePullBackOff`, restart count spikes, failed liveness/readiness probes.
- Agent reasoning grounded in real logs pulled from the cluster, not mock data.
- RAG retrieval against a knowledge base of runbooks specific to your actual services.
- Incident persistence in Postgres, survives restarts (Session 4 pattern).
- Formatted Teams notification via the Workflows webhook + Adaptive Cards (severity color, service name, summary, suggested action).
- A `/stats` or `/dashboard` endpoint to see recent incidents without opening Teams.

## Stretch Features (v2, later)

- Switch from polling to the Kubernetes Watch API for near-instant detection instead of a 30-60s delay.
- Adaptive Card action buttons ("Acknowledge", "Escalate") that call back into your FastAPI service via Microsoft Graph API.
- Pull richer signal from Prometheus/Grafana if that stack exists on your cluster (latency, error rate trends, not just crash events).
- Auto-update the knowledge base: when an incident resolves, optionally write a mini postmortem chunk back into the knowledge base for next time.

---

## Build Steps

### Step 1 — Cluster access
- Get a kubeconfig file or in-cluster service account with read access to pods, events, and logs.
- Verify access locally: `kubectl get pods --all-namespaces` works from your machine.
- Install the Python client: `pip install kubernetes`.
- Write a 10-line script that lists all pods and their status. This is the smoke test before anything else.

### Step 2 — The watcher
- Write a polling loop (APScheduler or a simple asyncio loop) that checks pod status every 30-60 seconds.
- Detect state changes: a pod that was `Running` is now `CrashLoopBackOff`, or `restart_count` increased since last check.
- Keep last-seen state in memory or Postgres so you only alert on NEW problems, not the same crash every poll cycle.
- **Also add the log-scanning channel** — see `session-6-open-issues-and-setup.md` for why pod status alone misses silent failures.

### Step 3 — Wire the watcher into the agent
- When the watcher detects a problem, call the incident agent the same way your `/alert` endpoint does today, just triggered internally instead of via HTTP.
- Pull real logs for the affected pod (`kubernetes` client has a `read_namespaced_pod_log` method) instead of the mock `get_recent_logs`.

### Step 4 — Knowledge base for your real services
- Rewrite the mock runbooks from Session 5-6 to reflect your actual services, actual past incidents, actual escalation policies.
- Re-ingest them into the pgvector knowledge base.

### Step 5 — Teams notification
- Set up a webhook via the Teams **Workflows app** (not the deprecated Incoming Webhook connector — see `session-6-open-issues-and-setup.md` for current steps).
- Build the `notify_team` tool to POST an Adaptive Card JSON payload to that URL, replacing the console print from earlier sessions.
- Test with a manually triggered fake incident before relying on the real watcher.

### Step 6 — End-to-end test
- Follow the staged testing approach in `session-6-open-issues-and-setup.md` — don't test against real production pods directly.
- Deliberately crash a disposable test pod and confirm the full pipeline fires: detection, reasoning, retrieval, persistence, Teams message.
- Check timing: how long from actual crash to Teams message appearing?

---

## Open Questions We Need Answered First

These aren't optional details. Claude Code can only build this smoothly if these are answered before we start, otherwise we'll hit walls mid-build guessing at your actual environment.

| Question | Why it matters |
|---|---|
| Do you have a kubeconfig file, or will this run inside the cluster (in-cluster service account)? | Changes how the Kubernetes client authenticates. Different code path entirely. |
| What permissions does your account have? Read-only viewer, or can you get a dedicated service account with pod/log read access? | Watching events and reading logs needs specific RBAC permissions. If you can't get them, we need a workaround or a scoped-down version. |
| Which namespace(s) should this watch? All of them, or a specific set? | Determines whether we filter the watcher and how noisy this gets. |
| Do the services already have liveness/readiness probes configured, and do they check real dependencies or just "is the process alive"? | If shallow, detection leans more heavily on the log-scanning channel — see the silent-failure discussion. |
| Is there a Prometheus/Grafana stack on the cluster already (the dark charcoal and green UI you saw might be this)? | If yes, this becomes a much richer detection source later, worth confirming now even if we don't use it in v1. |
| Who administers the Teams channel where this should post? Do you have permission to add a Workflows webhook? | Needed for Step 5. Some Teams admins lock this down. |
| Where will this actually run? Your laptop, a VM, or inside the cluster itself as a deployment? | Determines whether this is a long-running local script for now, or something we containerize and deploy properly. |
| Is there a staging/test namespace where you can safely crash a pod on purpose to test the pipeline? | Testing against production is risky. We want a safe sandbox — see the testing doc for exactly how this works. |

---

## Full Dependency List (for Claude Code)

Give Claude Code this list up front when you start building, so it sets up the environment correctly the first time instead of discovering missing pieces mid-build.

### Python packages

```
fastapi
uvicorn
sqlmodel
psycopg2-binary
pgvector
openai
openai-agents          # the Agents SDK
python-dotenv
kubernetes             # official k8s Python client
apscheduler            # for the polling loop
httpx                  # for posting to the Teams webhook
pydantic
```

### External services / accounts needed

- Kubernetes cluster access (kubeconfig or in-cluster service account) — see Open Questions.
- Supabase project with pgvector enabled (already set up from Session 4-5).
- OpenAI API key (already set up).
- Microsoft Teams channel with permission to add a Workflows webhook.

### Environment variables (`.env`)

```
OPENAI_API_KEY=
DATABASE_URL=                  # Supabase Postgres connection string
TEAMS_WEBHOOK_URL=             # from the Teams Workflows app
KUBECONFIG_PATH=               # or leave blank if running in-cluster
K8S_NAMESPACES=                # comma-separated list, or "all"
POLL_INTERVAL_SECONDS=45
```

### Things to have ready before the build session

- `kubectl` working locally against the target cluster (proof that access exists).
- Confirmation of which namespace(s) are safe to watch and test against.
- The Teams webhook URL already generated (via the Workflows app — see setup doc).
- 2-3 real runbooks written for your actual services (even rough drafts), to seed the knowledge base with something real instead of mock data.

---

## What Happens in Session 6

We won't build all six steps live in one session. Session 6 focuses on **Steps 1 through 3**: cluster access, the watcher (including the log-scanning channel for silent failures), and wiring it into your existing agent using real logs instead of mock ones.

Steps 4 through 6 (real knowledge base, Teams notification, end-to-end test) become the project you build out afterward, with support over WhatsApp as you go.

**Before Session 6:** get as many of the Open Questions answered as you can. Even partial answers help us plan the session instead of spending session time discovering blockers.

---

## Related Files

- `session-6-open-issues-and-setup.md` — the silent-failure detection gap in detail, current Teams webhook setup steps, and the staged end-to-end testing approach.
- `CLAUDE.md` — project conventions, skills references, and a glossary of every term used across this project, for whoever (or whatever) builds this.
