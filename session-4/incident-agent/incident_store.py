# Incident persistence: a plain JSON file (incidents.json), exactly as the Session 3 project.
# This is the "survives a restart" half. It is intentionally NOT in Postgres — the whole
# point of the assignment is to feel the difference between JSON-file persistence and the
# in-memory dict (now upgraded to Postgres) used for conversation history.

import json
from pathlib import Path
from datetime import datetime, timezone

INCIDENTS_FILE = Path(__file__).parent / "incidents.json"   # sits next to this module


def _load() -> list[dict]:
    if not INCIDENTS_FILE.exists():
        return []
    return json.loads(INCIDENTS_FILE.read_text(encoding="utf-8"))


def _save(incidents: list[dict]) -> None:
    INCIDENTS_FILE.write_text(json.dumps(incidents, indent=2), encoding="utf-8")


def create_incident_record(title: str, severity: str, description: str) -> dict:
    """Append a new incident with an auto-incrementing id and a UTC timestamp. Returns the row."""
    incidents = _load()
    next_id = (max((inc["id"] for inc in incidents), default=0)) + 1   # auto-increment
    incident = {
        "id": next_id,
        "title": title,
        "severity": severity,
        "description": description,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    incidents.append(incident)
    _save(incidents)
    return incident


def list_incidents() -> list[dict]:
    return _load()


def get_incident(incident_id: int) -> dict | None:
    return next((inc for inc in _load() if inc["id"] == incident_id), None)
