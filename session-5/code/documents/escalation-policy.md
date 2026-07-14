# Incident Escalation Policy

## Severity definitions
- **P1 (Critical):** Customer-facing outage with revenue or data loss. Examples: duplicate charges, unexpected database failover, total login outage. Page the incident commander immediately. Start a war room within 5 minutes.
- **P2 (High):** Significant degradation with a working mitigation or fallback. Examples: auth DB pool exhaustion (cached sessions survive), Stripe timeouts while the queue drains normally. Page the relevant service on-call directly. No war room required unless it escalates.
- **P3 (Low):** Minor degradation, no customer impact. Examples: Redis cache miss fallback, single replica restart. Create a ticket; handle during business hours.

## Who to page
- Auth incidents: page the database on-call first for pool/DB issues, otherwise the auth-service on-call.
- Payment incidents: page the payments lead for any P1; the payment-service on-call for P2.
- Database incidents: page the database on-call. Unexpected failover is always P1.

## Escalation timing
If a P2 is not mitigated within 30 minutes, escalate it to P1 and page the incident commander. If a P1 is not acknowledged within 5 minutes, escalate to the engineering manager.

## Golden rule
Match the severity to actual customer impact, not to how alarming the alert looks. A scary-looking alert with a working fallback is a P2. Historical precedent matters: if a runbook says a known pattern is P2, trust it unless the impact is clearly worse this time.
