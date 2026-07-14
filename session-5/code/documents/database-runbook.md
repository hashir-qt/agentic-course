# Postgres Database Runbook

## Overview
The primary Postgres cluster backs auth-service, payment-service, and the incident tracker. It runs as one primary with two read replicas. Automated failover is managed by Patroni.

## Symptom: high replication lag
Replication lag above 30 seconds means read replicas are serving stale data. Common causes are a long-running analytics query on a replica or a spike in write volume on the primary.

## Mitigation for replication lag
1. Identify long-running queries with `pg_stat_activity` where state = 'active' and query duration exceeds 5 minutes.
2. Cancel offending analytics queries with `pg_cancel_backend(pid)`.
3. If lag is write-driven, throttle the batch import jobs until lag recovers below 5 seconds.

## Connection pool guidance
Every service should use a bounded connection pool. Unbounded pools are the root cause of most database incidents. The cluster max_connections is 200, shared across all services. If a single service pins more than 80 connections, alert the database on-call.

## Failover
Patroni promotes a replica automatically if the primary is unreachable for 30 seconds. Manual failover should only be triggered during a maintenance window. Failover is P1 if it happens unexpectedly, because in-flight transactions are lost.
