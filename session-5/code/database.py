# Database layer: engine, table creation (+ pgvector extension), and the session dependency.
# Same shape as Session 4, with one addition: we enable the pgvector extension before
# creating tables, because the KnowledgeChunk table has a vector(1536) column.

import os                                          # to read DATABASE_URL from the environment
from sqlmodel import SQLModel, Session, create_engine, text  # ORM engine/session + raw SQL helper
from dotenv import load_dotenv                      # load .env

load_dotenv(override=True)                          # .env wins over any stale shell variables

DATABASE_URL = os.getenv("DATABASE_URL")            # Supabase Postgres connection string (use the Session pooler)
if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is not set. Add your Supabase Session-pooler connection string to .env:\n"
        "  DATABASE_URL=postgresql://postgres.<ref>:<pw>@aws-0-<region>.pooler.supabase.com:5432/postgres"
    )
if DATABASE_URL.startswith("postgres://"):          # SQLAlchemy 2.0 requires the 'postgresql://' scheme
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

engine = create_engine(DATABASE_URL, echo=False, pool_pre_ping=True)  # connection pool; pre_ping recycles dead conns


def create_db_tables() -> None:
    """Enable pgvector (step 1) then create all tables (step 2). Safe to call every startup."""
    with engine.connect() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))  # must exist before the vector column is created
        conn.commit()
    SQLModel.metadata.create_all(engine)            # create tables registered on the metadata (models imported first)


def get_session():
    """Yield a DB session per request; FastAPI's Depends() closes it automatically after."""
    with Session(engine) as session:
        yield session
