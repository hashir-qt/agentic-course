# auth-service Runbook

## Overview
The auth-service handles login, token issuance, and session validation. It depends on a Postgres database and a Redis cache. It runs 6 replicas behind the internal load balancer.

## Symptom: elevated 5xx errors on /login
First check the database connection pool. The most common cause of auth-service outages is DB connection pool exhaustion. When the pool is exhausted, login requests queue and eventually time out with 503 responses.

## DB pool exhaustion
auth-service DB pool exhaustion has happened 3 times historically. It is always classified as P2, not P1, because a retry usually succeeds and cached sessions remain valid. Do NOT create a P1 incident for this. Page the on-call database engineer directly instead of opening a ticket.

To confirm pool exhaustion: check the `pg_stat_activity` count and the `auth_db_pool_in_use` metric. If in-use connections are pinned at the max (default 20), the pool is exhausted.

## Mitigation
1. Restart the replica with the highest connection count to release leaked connections.
2. If the issue persists across replicas, temporarily raise `AUTH_DB_POOL_SIZE` from 20 to 40 and redeploy.
3. Verify login success rate recovers above 99% before closing.

## Redis cache failure
If Redis is unreachable, auth-service falls back to direct DB validation, which is slower but functional. This is P3 unless login latency exceeds 2 seconds.
