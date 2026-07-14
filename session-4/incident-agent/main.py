# DevOps Incident Agent + Persistent Incident Memory — application entry point.
#
# Session 3 project: an AI first-responder agent (4 tools) behind FastAPI, incidents in JSON.
# Session 4 project: conversation history moved to Postgres, with a sliding window,
#                    cached summaries, and a /stats endpoint.
#
# Endpoints:
#   POST   /alert                 -> run the agent on an alert; persists the conversation to Postgres
#   GET    /incidents             -> list incidents (from incidents.json)
#   GET    /incidents/{id}        -> one incident
#   GET    /stats/{session_id}    -> message count, est. tokens, summarizations
#   DELETE /summaries/{session_id}-> invalidate cached summary (stretch)
#   GET    /health                -> service status
#
# Run it (from inside session-4/incident-agent):
#   uvicorn main:app --reload
# Docs at: http://localhost:8000/docs

from contextlib import asynccontextmanager
from fastapi import FastAPI

import models                      # noqa: F401 — importing registers the incident_* tables on the metadata
from database import create_db_tables
from routers import alert, incidents, stats, health


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_tables()             # startup: create incident_conversation/message/summary tables
    yield
    # shutdown: nothing to clean up


app = FastAPI(
    lifespan=lifespan,
    title="DevOps Incident Agent",
    openapi_tags=[
        {"name": "Alert", "description": "Submit an alert; the agent investigates and acts."},
        {"name": "Incidents", "description": "Incidents the agent created (JSON file, survives restart)."},
        {"name": "Stats", "description": "Conversation cost + summary caching visibility."},
        {"name": "Health", "description": "Service status."},
    ],
)

app.include_router(alert.router)
app.include_router(incidents.router)
app.include_router(stats.router)
app.include_router(health.router)
