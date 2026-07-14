# Session 5 · RAG: Foundations & Retrieval — application entry point.
# Thin entry: create the app, enable pgvector + create tables on startup, register routers.
#   database.py   -> engine, get_session, create_db_tables (+ pgvector extension)
#   models.py     -> KnowledgeChunk (vector column)
#   chunking.py   -> chunk_text
#   embeddings.py -> embed_text (text-embedding-3-small)
#   ingestion.py  -> ingest_document
#   routers/      -> search.py (POST /search) + health.py
#
# Ingest documents first:  python ingest.py
# Then run the API:        uvicorn main:app --reload
# Docs at: http://localhost:8000/docs

from contextlib import asynccontextmanager
from fastapi import FastAPI

import models                      # noqa: F401 — importing registers the table on SQLModel.metadata
from database import create_db_tables
from routers import search, health


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_tables()             # startup: enable pgvector + create tables if they don't exist
    yield
    # shutdown: nothing to clean up


app = FastAPI(
    lifespan=lifespan,
    title="Knowledge Retrieval Service",
    openapi_tags=[
        {"name": "Search", "description": "Semantic search over ingested runbooks/postmortems (RAG retrieval)."},
        {"name": "Health", "description": "Liveness check."},
    ],
)

app.include_router(search.router)  # POST /search
app.include_router(health.router)  # GET /health
