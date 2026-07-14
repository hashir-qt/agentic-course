# Postmortem: auth-service outage 2025-03-14

## Summary
On 2025-03-14, auth-service returned elevated 503 errors for 42 minutes between 14:03 and 14:45 UTC. Root cause was database connection pool exhaustion triggered by a deploy that leaked connections.

## Impact
Login success rate dropped to 71%. Roughly 18,000 login attempts failed. Existing sessions with valid cached tokens were unaffected, which is why this was classified P2 rather than P1.

## Root cause
A code change in the deploy at 13:58 introduced a code path that opened a database connection inside a request handler but did not return it to the pool on the error branch. Under load, leaked connections accumulated until the pool (size 20) was fully exhausted.

## Resolution
The on-call engineer restarted the replicas to release leaked connections, then rolled back the 13:58 deploy. Login success recovered to 99.6% by 14:45.

## Action items
1. Add a connection-leak lint check to CI.
2. Add an alert on `auth_db_pool_in_use` crossing 80% of max.
3. Update the auth-service runbook to note that DB pool exhaustion is P2 and should page the DB on-call directly. (Done.)

## Lessons learned
This is the third occurrence of auth DB pool exhaustion. The pattern is consistent: a deploy leaks connections, the pool exhausts under load, logins fail but cached sessions survive. Treat it as P2 and page the database engineer.
