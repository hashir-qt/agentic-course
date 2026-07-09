# Database layer: the engine, table creation, and the per-request session dependency.
# Everything that knows about "how we connect to Postgres" lives here and nowhere else.
#
# We use Supabase (managed Postgres). Get the connection string from:
#   Supabase dashboard > Settings > Database > Connection string > URI
# and put it in .env as DATABASE_URL, e.g.:
#   DATABASE_URL=postgresql://postgres:<password>@<host>:5432/postgres

import os                                          # to read DATABASE_URL from the environment
from sqlmodel import SQLModel, Session, create_engine  # ORM engine + session + metadata
from dotenv import load_dotenv                      # load .env

load_dotenv(override=True)                          # .env wins over any stale shell variables

DATABASE_URL = os.getenv("DATABASE_URL")            # the Supabase Postgres connection string
if not DATABASE_URL:                                # fail loudly instead of silently falling back
    raise RuntimeError(
        "DATABASE_URL is not set. Add your Supabase connection string to .env:\n"
        "  DATABASE_URL=postgresql://postgres:<password>@<host>:5432/postgres\n"
        "(Supabase dashboard > Settings > Database > Connection string > URI)"
    )

# Supabase sometimes hands out a 'postgres://' URL; SQLAlchemy 2.0 requires 'postgresql://'.
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

engine = create_engine(DATABASE_URL, echo=False, pool_pre_ping=True)  # connection pool; pool_pre_ping recycles dead conns


def create_db_tables() -> None:
    """Create all tables registered on SQLModel.metadata if they don't exist.
    Call this once on startup. Models must be imported first so they register."""
    SQLModel.metadata.create_all(engine)


def get_session():
    """Yield a DB session per request; FastAPI's Depends() closes it automatically after."""
    with Session(engine) as session:
        yield session
