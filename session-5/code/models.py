# Database model (deck slide 9): one row per retrievable chunk of a document.

from datetime import datetime                      # timestamp for each row
from typing import Optional                        # Optional[int] for the auto-generated id
from sqlmodel import SQLModel, Field, Column        # ORM base + column config
from pgvector.sqlalchemy import Vector              # the vector column type (pip install pgvector)


class KnowledgeChunk(SQLModel, table=True):        # table=True -> a real Postgres table
    id: Optional[int] = Field(default=None, primary_key=True)  # Postgres auto-generates the id
    source: str                                    # which document this chunk came from, e.g. "auth-service-runbook.md"
    content: str                                   # the actual chunk of text (this is what the model reads)
    embedding: list[float] = Field(sa_column=Column(Vector(1536)))  # 1536 = text-embedding-3-small's output size
    created_at: datetime = Field(default_factory=datetime.utcnow)
