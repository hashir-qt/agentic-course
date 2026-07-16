# CLAUDE.md — Kubernetes Incident Response Agent

This file is context for Claude Code (or any other agent working on this repo). Read this before writing any code. It exists so you don't have to guess architecture, conventions, or terminology from scratch.

---

## Project Overview

An agent that watches a Kubernetes cluster, detects problems (crashes, silent errors), reasons about severity using real logs plus a RAG-retrieved knowledge base of runbooks, persists incidents to Postgres, and notifies a Microsoft Teams channel with a formatted Adaptive Card.

This is not a greenfield build. It extends an existing FastAPI + OpenAI Agents SDK incident agent that already has: tool-calling, Postgres persistence, conversation history with summarization, and a pgvector knowledge base pattern. This project adds real Kubernetes detection and real Teams notification on top of that foundation. Do not rebuild what already exists — extend it.

---

## Architecture (current target state)

```
Kubernetes cluster
      │
      ▼
[Watcher: polls pod status + scans logs every 30-60s]
      │
      ▼  (on detected problem)
[Incident Agent: OpenAI Agents SDK]
      │
      ├─→ pulls real pod logs (kubernetes client)
      ├─→ search_knowledge_base() → pgvector retrieval (RAG)
      ├─→ reasons about severity, grounded in retrieved runbook content
      ├─→ writes incident record → Postgres
      └─→ notify_teams() → Adaptive Card → Teams Workflows webhook
```

Two independent detection channels feed the watcher — see `session-6-open-issues-and-setup.md` for why both are necessary:
1. **Pod status changes** (CrashLoopBackOff, OOMKilled, restart spikes, failed probes) — from the Kubernetes API.
2. **Log pattern scanning** (ERROR/FATAL/Exception patterns) — runs every poll cycle regardless of pod status, to catch silent failures that don't crash anything.

---

## Tech Stack

- **FastAPI** — service layer, async throughout
- **OpenAI Agents SDK** — `Agent`, `Runner`, `function_tool` for the incident agent
- **SQLModel** — all database models and queries (Pydantic + SQLAlchemy)
- **Postgres via Supabase** — persistence, with `pgvector` extension enabled for the knowledge base
- **`kubernetes`** (official Python client) — cluster access, pod status, log retrieval
- **`apscheduler`** — the polling loop for the watcher
- **`httpx`** — posting to the Teams webhook
- **OpenAI embeddings** (`text-embedding-3-small`) — for the RAG knowledge base

Full dependency list and required environment variables are in `project-spec-k8s-incident-agent.docx`. Check that file before assuming a package isn't already accounted for.

---

## Conventions to Follow

### Database access pattern
Always use the `select + where + exec` pattern already established in this project. Don't introduce raw SQL strings or a different ORM style.

```python
statement = select(Model).where(Model.field == value)
result = db.exec(statement).first()   # or .all()
```

Writes: `db.add(obj)` then `db.commit()`. Use `db.refresh(obj)` when you need an auto-generated ID back immediately after insert.

### Agent tools
Every tool is a plain Python function decorated with `@function_tool`. The docstring IS the tool description the model sees — write it as if explaining the tool to the model, not as an internal code comment. Type hints define the parameter schema; don't skip them.

### Agent instructions
Give the agent the reasoning framework, not hardcoded decision logic. Severity assessment, tool call ordering, and escalation decisions belong in the agent's judgment, grounded by retrieved context — not in `if/else` blocks in Python. If you find yourself writing conditional logic that decides severity in code, that logic belongs in the agent's instructions or the knowledge base instead.

### Async everywhere
All FastAPI route handlers and any function that calls `Runner.run()` must be `async def`. Don't mix in blocking calls (e.g. `requests` instead of `httpx`) inside async functions — it blocks the event loop for every other concurrent request.

### Mock data being replaced
Earlier sessions used mock dictionaries for `check_service_status` and `get_recent_logs`. This project replaces those mocks with real Kubernetes API calls. When editing these tools, preserve the same function signature and return shape so nothing else downstream needs to change — only the internals swap from a dict lookup to a real API call.

---

## Skills

Check `/mnt/skills/user/` (or wherever project-specific skills live in this environment) before building any of the following — don't build these from first principles if a skill already documents the pattern:

- **`kubernetes-detection`** — if this skill exists, it documents the specific k8s API calls for pod status, events, and log retrieval used in this project. Check it before writing new Kubernetes client code.
- **`rag-ingestion`** — chunking size, embedding pipeline, and pgvector query patterns already established in Sessions 5-6. Reuse this pattern exactly; don't reinvent chunking logic.
- **`teams-notifications`** — Adaptive Card payload shape and the Workflows webhook posting pattern. See `session-6-open-issues-and-setup.md` for the current (non-deprecated) setup method if this skill doesn't exist yet.
- **`agent-tool-patterns`** — the `@function_tool` conventions, docstring-as-description pattern, and instructions-over-hardcoding philosophy used throughout this project.

If none of these skill files exist yet, treat this CLAUDE.md section as the spec for creating them — each pattern documented above is reusable enough to deserve its own skill file rather than being re-explained in every session.

---

## Project Glossary (quick reference — don't re-derive these from scratch)

**Agent** — an LLM configured with instructions (system prompt) and tools. Not the loop itself, just the definition. Built with the OpenAI Agents SDK `Agent` class.

**Runner** — executes the agent loop: model call → tool execution → feed result back → repeat until the model produces a final answer. `Runner.run(agent, input)`.

**RAG (Retrieval-Augmented Generation)** — retrieve relevant text from a knowledge base before generating an answer, so the model's output is grounded in real documents instead of training data alone or nothing at all.

**Embedding** — a list of numbers (1536 of them, from `text-embedding-3-small`) representing the meaning of a piece of text. Similar meaning → nearby vectors, regardless of shared words.

**Chunk** — a bite-sized piece of a document (a few hundred characters), small enough to be about one specific thing, large enough to be self-contained. Documents get split into chunks before embedding.

**Cosine similarity / cosine distance** — the number (-1 to 1) measuring how aligned two vectors are. 1 = very similar meaning, 0 = unrelated, -1 = opposite. `pgvector`'s `cosine_distance()` computes this directly in a SQL query.

**Context window** — the fixed-size input the model can see in one call: system prompt + conversation history + retrieved chunks + tool descriptions + the current message. Everything beyond this window doesn't exist for that call.

**Sliding window (conversation management)** — once conversation history exceeds a threshold, summarize the oldest messages into one compact block and keep only the most recent N messages verbatim, to control token cost and avoid "lost in the middle" attention problems.

**CrashLoopBackOff** — a Kubernetes pod state meaning the container keeps crashing and Kubernetes keeps restarting it, with increasing backoff delay between attempts.

**OOMKilled** — a pod was killed because it exceeded its memory limit (Out Of Memory).

**Liveness probe / Readiness probe** — Kubernetes health checks. Liveness = "should this container be restarted?" Readiness = "should this pod receive traffic?" Both are only as good as what they actually check — a shallow probe (just "is the process alive") misses application-level failures. See the silent-failure discussion in `session-6-open-issues-and-setup.md`.

**Adaptive Card** — a structured JSON format for rich, formatted messages in Microsoft Teams (and other Microsoft surfaces), supporting text formatting, colors, and interactive elements. This is what `notify_teams()` posts.

**Teams Workflows webhook** — the current (2026) method for posting messages to a Teams channel via a POST request to a URL, replacing the deprecated "Incoming Webhook" connector. Built on Power Automate under the hood, but functions the same way from the calling code's perspective: get a URL, POST JSON to it.

**Severity levels (P1-P4)** — P1 = fully down, users impacted. P2 = degraded, partial impact. P3 = warning signs, no immediate impact. P4 = informational, no action needed. The agent assigns these based on reasoning, not hardcoded rules.

---

## Known Design Gaps (don't "fix" these without discussion)

- **Polling, not the Watch API.** The watcher currently polls every 30-60 seconds rather than using Kubernetes' live Watch API. This is intentional for v1 — simpler to build and debug. Don't silently upgrade to Watch API; that's a documented stretch goal, flag it if you think it's worth doing now.
- **No interactive Teams buttons yet.** Notifications are one-way (agent → Teams). "Acknowledge" or "Escalate" buttons that call back into the API require Microsoft Graph API and additional auth — deliberately out of scope for v1.
- **Detection namespace scope may be incomplete.** Confirm which namespaces are actually being watched before assuming coverage is complete — see the Open Questions in the project spec doc.

---

## Files to Read Before Starting Work

1. `project-spec-k8s-incident-agent.docx` — full architecture, build steps, dependency list, open questions.
2. `session-6-open-issues-and-setup.md` — the silent-failure detection gap, Teams webhook setup (current method), and the staged end-to-end testing approach.
3. This file.

Do not start writing Kubernetes client code, Teams notification code, or RAG ingestion code without having read all three.
