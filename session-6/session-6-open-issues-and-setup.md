# Session 6 — Open Issues, Teams Setup, and Testing Strategy

Three things the project spec left unresolved. Read this before Claude Code starts building, since all three change the actual implementation.

---

## 1. The Silent Failure Problem

**The gap:** if a pod has no crashes, no restarts, and passes its liveness/readiness probes, the watcher sees nothing wrong — even if the service is actually broken.

This is a real limitation, not an edge case. Kubernetes only tracks **process-level health**: is the container running, did it crash, did the configured probes pass. It knows nothing about **application-level health**: is the service actually doing its job correctly.

Concrete example: `payment-service` is up, passes its liveness probe (which just checks "is the process alive"), but every request is silently returning `500` because of a bad deploy. Kubernetes sees a perfectly healthy pod. Your watcher sees nothing. The only signal is in the logs.

### Why this happens

Most liveness probes are shallow by default — they check "does the process respond on port X," not "is the process doing its job." A probe can pass while the actual business logic is completely broken.

### The fix: a second detection channel

Don't rely on pod status events alone. Add a **log-scanning pass** that runs on every poll cycle, independent of whether Kubernetes thinks the pod is healthy:

- On each poll (every 30-60s), pull the last N lines of logs for every watched pod — healthy or not.
- Pattern-match for `ERROR`, `FATAL`, `Exception`, `Traceback`, or custom patterns specific to your services (e.g. `"500 Internal Server Error"`, `"connection refused"`).
- If the error rate crosses a threshold (e.g. more than 5 ERROR lines in the last poll window), treat that as a detected problem — even though the pod is "Running" and "Ready" from Kubernetes' point of view.

This means the watcher has **two independent triggers**, not one:

| Trigger | Source | Catches |
|---|---|---|
| Pod status change | Kubernetes API (pod phase, restart count, probe failures) | Crashes, restarts, resource exhaustion |
| Log pattern match | Log content, scanned every poll cycle | Silent errors, bad deploys, logic bugs that don't crash the process |

### What you still can't catch this way

- Extremely slow responses that don't log errors (a service that's just "hanging" without throwing exceptions). This needs actual synthetic request testing — periodically calling a real endpoint and timing the response — which is a stretch goal, not v1.
- Errors your logging doesn't actually log. If a service silently returns wrong data without logging anything, no log-scanning approach catches it. This is a logging-quality problem in the service itself, not something the agent can fix from outside.

### Action item before building

Check whether your services' liveness/readiness probes check real dependencies (database connection, downstream service reachability) or just "is the process alive." If it's the latter, that's worth improving on its own, separate from this project — better probes mean Kubernetes itself catches more, and your watcher needs to do less compensating.

---

## 2. Getting a Teams Webhook (Updated — the old way is being retired)

**Important:** if you've seen tutorials mentioning "Incoming Webhook" as a Teams *Connector*, that's the legacy method. Microsoft is retiring Office 365 Connectors in Teams, with the final shutdown rolling out **May 18–22, 2026**. Since we're already past the "stop creating new ones" cutoff, don't set this up the old way — it may already be blocked for new webhooks in your tenant, and it will stop working entirely regardless.

The current correct method is the **Workflows app** (built on Power Automate). Functionally it does the same job — gives you a URL, you POST JSON to it, a message shows up in the channel — just configured differently.

### Steps to set it up

1. Open the Teams channel where you want incidents to post.
2. Click the **`...`** (more options) next to the channel name.
3. Select **Workflows**.
4. Search the template gallery for **"webhook"**. Choose the template called **"Post to a channel when a webhook request is received."**
5. It'll ask you to confirm the connection (should auto-populate with your account) and pick the target **team + channel**. Confirm.
6. Choose **"Edit in advanced mode"** rather than just clicking Create — you'll want to see and adjust the payload shape.
7. Once created, the workflow gives you a **webhook URL**. This is what goes in your `.env` as `TEAMS_WEBHOOK_URL`.
8. Test it immediately with a plain `curl` before wiring it into the agent:

```bash
curl -X POST "<YOUR_WEBHOOK_URL>" \
  -H "Content-Type: application/json" \
  -d '{"text": "Test message from setup"}'
```

If a message shows up in the channel, the webhook works. Now build the Adaptive Card payload on top of it.

### Payload format

The Workflows webhook accepts either a simple `MessageCard`-style payload or a full **Adaptive Card**. Since you want severity colors and structured fields (service name, severity, summary, suggested action), use an Adaptive Card:

```python
import httpx

async def notify_teams(webhook_url: str, service: str, severity: str,
                        summary: str, suggested_action: str):
    severity_colors = {
        "P1": "attention",   # red
        "P2": "warning",     # yellow
        "P3": "good",        # green
        "P4": "default",
    }

    payload = {
        "type": "message",
        "attachments": [{
            "contentType": "application/vnd.microsoft.card.adaptive",
            "content": {
                "type": "AdaptiveCard",
                "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
                "version": "1.4",
                "body": [
                    {
                        "type": "TextBlock",
                        "text": f"{severity} — {service}",
                        "weight": "bolder",
                        "size": "medium",
                        "color": severity_colors.get(severity, "default"),
                    },
                    {
                        "type": "TextBlock",
                        "text": summary,
                        "wrap": True,
                    },
                    {
                        "type": "TextBlock",
                        "text": f"**Suggested action:** {suggested_action}",
                        "wrap": True,
                    },
                ],
            },
        }],
    }

    async with httpx.AsyncClient() as client:
        response = await client.post(webhook_url, json=payload)
        return response.status_code
```

### Known limitations (as of this transition period)

- No custom bot icon or display name — messages post as the default "Flow bot" identity. Cosmetic only, doesn't affect functionality.
- Interactive buttons on cards (e.g. an "Acknowledge" button) require the full Adaptive Card format and additional Power Automate configuration to handle the callback — this is the v2 stretch goal from the project spec, not v1.
- Private channel support was still rolling out as of early 2026 — if your target channel is private, confirm it actually works before relying on it; public/standard channels are safest for v1.

---

## 3. End-to-End Testing Strategy

You can't safely test this against production pods by actually breaking something important. Here's a safe, staged approach.

### Stage 1 — Test the notification path alone (no cluster involved)

Before touching Kubernetes at all, confirm the Teams webhook works in isolation:

```python
await notify_teams(
    webhook_url=TEAMS_WEBHOOK_URL,
    service="test-service",
    severity="P3",
    summary="This is a manual test, not a real incident.",
    suggested_action="No action needed. Testing the pipeline.",
)
```

If this posts to Teams correctly, the notification half of the pipeline is proven, independent of everything else.

### Stage 2 — Test the watcher against a throwaway pod

Don't test against real services. Create a disposable test deployment specifically for breaking on purpose:

```bash
kubectl create namespace incident-agent-test
kubectl run crash-test --image=busybox --namespace=incident-agent-test \
  --restart=Always -- sh -c "exit 1"
```

This pod will immediately crash-loop (`busybox` exits right away, Kubernetes restarts it, it exits again). Point your watcher at the `incident-agent-test` namespace and confirm it detects the `CrashLoopBackOff` state within one poll cycle.

Clean up afterward:
```bash
kubectl delete namespace incident-agent-test
```

### Stage 3 — Test the log-scanning channel

Deploy a pod that stays "Running" and "Ready" but logs errors on purpose:

```bash
kubectl run log-error-test --image=busybox --namespace=incident-agent-test \
  --restart=Always -- sh -c "while true; do echo 'ERROR: simulated failure'; sleep 5; done"
```

This pod never crashes — Kubernetes sees it as perfectly healthy. Confirm your log-scanning pass still flags it as a problem. This directly tests the fix for the silent-failure gap above.

### Stage 4 — Full pipeline test

With both the crash-test and log-error-test pods running in the test namespace, confirm:

- Both get detected (via their respective channels).
- The agent pulls real logs for each.
- The agent calls `search_knowledge_base(...)` and gets something back (even a generic "no specific runbook found for this" result is fine at this stage).
- An incident record is created in Postgres.
- A Teams message posts, with the correct severity and service name for each.

### Stage 5 — Timing check

Once the pipeline works, measure the actual delay: how long from the pod entering a bad state to the Teams message appearing? This is a function of your `POLL_INTERVAL_SECONDS` setting plus processing time. If it's too slow for real incident response, that's the signal to move to the Kubernetes Watch API (near-instant) instead of polling — the v2 stretch goal from the project spec.

### What "done" looks like for Session 6

You don't need to run this against real production services before it's considered working. A fully proven pipeline against the disposable test namespace is a legitimate, complete test. Pointing it at real namespaces is a separate, later step — one where you'll want to run it in "detect and log only, don't post to Teams yet" mode for a day or two first, just to see what it flags before trusting it with real notifications.
