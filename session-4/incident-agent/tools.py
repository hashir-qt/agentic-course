# The tools the incident agent can call (Session 3 project, Tools to Build).
# Each is a plain function decorated with @function_tool. The docstring becomes the
# tool description; the type hints become the parameter schema. The AGENT decides which
# to call and in what order — none of the decision logic is hardcoded here.

from agents import function_tool
import incident_store


# ---- Tool 1: check_service_status ------------------------------------------
_MOCK_STATUSES = {
    "auth-service": "DOWN since 14:32 UTC. 0/3 replicas running.",
    "payment-service": "DEGRADED. 2/3 replicas. Latency 2400ms.",
    "user-service": "HEALTHY. 3/3 replicas. Latency 45ms.",
    "notification-service": "HEALTHY. 2/2 replicas.",
    "search-service": "DEGRADED. High memory usage (92%).",
}


@function_tool
def check_service_status(service_name: str) -> str:
    """Return the current operational status for a given service name."""
    return _MOCK_STATUSES.get(
        service_name.lower().strip(),
        f"No data for '{service_name}'. This service is not in the monitoring registry.",
    )


# ---- Tool 2: get_recent_logs -----------------------------------------------
_MOCK_LOGS = {
    "auth-service": (
        "14:32:01 ERROR Connection to DB pool exhausted. Max 50 reached.\n"
        "14:32:02 ERROR Failed to authenticate user req-4521. DBPoolExhausted.\n"
        "14:32:03 WARN  Retry attempt 3/3 for DB connection.\n"
        "14:32:04 ERROR Service health check failed. Shutting down replica-2.\n"
        "14:31:55 INFO  Successfully processed auth request req-4520."
    ),
    "payment-service": (
        "14:20:11 WARN  Stripe API latency 2400ms (threshold 1000ms).\n"
        "14:20:12 WARN  Charge queue depth rising: 340 pending.\n"
        "14:20:09 INFO  Charge ch-8821 processed in 2310ms.\n"
        "14:20:05 INFO  Charge ch-8820 processed in 210ms."
    ),
    "search-service": (
        "14:05:00 WARN  Memory usage at 92% (threshold 85%).\n"
        "14:05:01 INFO  Query q-551 served in 120ms.\n"
        "14:04:58 INFO  GC pause 40ms."
    ),
    "notification-service": (
        "14:00:10 INFO  Deployment v2.3.1 completed successfully.\n"
        "14:00:11 INFO  All health checks passing. 2/2 replicas ready."
    ),
    "user-service": (
        "13:59:00 INFO  Request u-1201 served in 45ms.\n"
        "13:59:01 INFO  All replicas healthy."
    ),
}


@function_tool
def get_recent_logs(service_name: str) -> str:
    """Return the most recent log lines for a given service, to help assess root cause."""
    return _MOCK_LOGS.get(
        service_name.lower().strip(),
        f"No logs available for '{service_name}'.",
    )


# ---- Tool 3: create_incident (writes to incidents.json) --------------------
@function_tool
def create_incident(title: str, severity: str, description: str) -> str:
    """Create an incident ticket. severity must be one of P1, P2, P3, P4 (you decide which)."""
    incident = incident_store.create_incident_record(title, severity, description)
    return f"Incident #{incident['id']} created ({severity}): {title}"


# ---- Tool 4: notify_team ---------------------------------------------------
@function_tool
def notify_team(channel: str, message: str) -> str:
    """Notify a Slack channel. You choose the channel based on severity."""
    print(f"[SLACK -> {channel}] {message}")        # mock notification to the console
    return f"Notified {channel}: {message}"


# ---- Tool 5 (stretch): escalate_to_human -----------------------------------
@function_tool
def escalate_to_human(reason: str) -> str:
    """Escalate to a human on-call engineer when you are not confident enough to act alone."""
    print(f"[ESCALATION] Human paged. Reason: {reason}")
    return f"Escalated to human on-call. Reason: {reason}"
