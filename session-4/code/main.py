# Session 4 · Memory & Persistence — application entry point.
# This file stays thin: create the app, create tables on startup, register routers.
# All the real logic lives in its own module:
#   database.py  -> engine, get_session, create_db_tables
#   models.py    -> SQLModel tables (Conversation, Message, ConversationSummary)
#   schemas.py   -> Pydantic request/response models
#   agent.py     -> the Agent + sliding-window/summarization
#   routers/     -> chat.py (conversation endpoints) + health.py
#
# Run it (from inside session-4/code):
#   uvicorn main:app --reload
# Docs at: http://localhost:8000/docs

from contextlib import asynccontextmanager
from fastapi import FastAPI

import models                      # noqa: F401 — importing registers the tables on SQLModel.metadata
from database import create_db_tables
from routers import chat, health


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ---- startup: runs once when the server boots ----
    create_db_tables()             # create tables if they don't exist (models imported above register them)
    yield
    # ---- shutdown: nothing to clean up for now ----


app = FastAPI(
    lifespan=lifespan,             # wire the startup/shutdown handler into the app
    title="Agent Memory Service",
    openapi_tags=[
        {"name": "Chat", "description": "Talk to the agent. History is persisted and survives restarts."},
        {"name": "Health", "description": "Liveness check."},
    ],
)

app.include_router(chat.router)    # mount all /chat, /history, /sessions, /clear, /stats routes
app.include_router(health.router)  # mount /health


# THE MOMENT (slide 11):
#   1. Chat for 3 turns with the same session_id — it works.
#   2. Stop the server (Ctrl+C) and start it again.
#   3. Same session_id — it remembers EVERYTHING (loaded from the database).
#   4. Open the Supabase dashboard and see every row.
#
# SETUP (required — this app uses Supabase Postgres):
#   Add to .env:  DATABASE_URL=postgresql://postgres:<pw>@<host>:5432/postgres
#   (Supabase: Settings > Database > Connection string. Use the URI form.)
