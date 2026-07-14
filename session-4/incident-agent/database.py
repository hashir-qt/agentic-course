# Database layer: engine, table creation, and the per-request session dependency.
# Conversation history lives here (Postgres). Incidents do NOT — they stay in a JSON file.

import os
from sqlmodel import SQLModel, Session, create_engine
from dotenv import load_dotenv

load_dotenv(override=True)                          # .env wins over any stale shell variables

DATABASE_URL = os.getenv("DATABASE_URL")            # Supabase Postgres (use the Session pooler on IPv4 networks)
if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is not set. Add your Supabase Session-pooler connection string to .env:\n"
        "  DATABASE_URL=postgresql://postgres.<ref>:<pw>@aws-0-<region>.pooler.supabase.com:5432/postgres"
    )
if DATABASE_URL.startswith("postgres://"):          # SQLAlchemy 2.0 requires the 'postgresql://' scheme
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

engine = create_engine(DATABASE_URL, echo=False, pool_pre_ping=True)


def create_db_tables() -> None:
    """Create the incident_* tables if they don't exist. Models must be imported first."""
    SQLModel.metadata.create_all(engine)


def get_session():
    """Yield a DB session per request; FastAPI's Depends() closes it automatically after."""
    with Session(engine) as session:
        yield session
