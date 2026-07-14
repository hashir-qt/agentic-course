# Postmortem: payment-service degradation 2025-05-02

## Summary
On 2025-05-02, payment-service experienced elevated charge failures for 1 hour 20 minutes between 20:10 and 21:30 UTC. Root cause was an upstream Stripe API degradation, not a fault in our service.

## Impact
Charge success rate dropped to 88%. About 3,400 charges were delayed. No charges were lost because the store-and-forward queue captured and retried them once Stripe recovered. No duplicate charges occurred.

## Root cause
Stripe reported degraded API performance in the eu-west region. Our 10-second timeout on Stripe calls was being hit repeatedly, causing the retry worker to back up. Queue depth peaked at 3,900 pending charges, just under the 5,000 threshold that would have escalated this to P1.

## What went right
The on-call engineer correctly checked the Stripe status page first and did NOT restart payment-service, which would not have helped. They enabled store-and-forward mode, and the queue drained cleanly after Stripe recovered at 21:15.

## Action items
1. Lower the P1 escalation threshold for queue depth from 5000 to 4000, since we came close.
2. Add a dashboard panel for Stripe upstream latency.
3. Document that Stripe timeouts are an upstream P2, not a service restart situation. (Added to runbook.)

## Lessons learned
When charges fail, always check whether the cause is upstream before touching our own service. Restarting a healthy service during an upstream outage wastes time and can drop the in-memory queue.
