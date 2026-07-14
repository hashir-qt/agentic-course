# payment-service Runbook

## Overview
The payment-service processes charges through the Stripe API and records transactions in the payments Postgres database. It is a tier-1 service: any downtime directly loses revenue.

## Symptom: charges failing or timing out
The most frequent cause is an upstream Stripe API timeout. payment-service sets a 10-second timeout on Stripe calls. If Stripe is degraded, charges queue and the retry worker backs up.

## Stripe timeouts
Check the Stripe status page first. If Stripe reports degraded performance, this is an upstream issue — do not restart payment-service, it will not help. Enable the payment queue in "store and forward" mode so charges are recorded and retried automatically when Stripe recovers. Stripe timeouts are P2 while the queue is draining normally, and escalate to P1 only if the queue depth exceeds 5000 pending charges.

## Symptom: duplicate charges
Duplicate charges are always P1. Immediately enable idempotency-key enforcement and page the payments lead. Never resolve a duplicate-charge incident without a reconciliation report.

## Database migrations
Never run payment schema migrations during business hours (09:00-18:00 UTC). Migrations lock the transactions table and will cause charge failures.
