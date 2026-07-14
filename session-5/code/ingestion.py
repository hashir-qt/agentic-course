# Step 4 (deck slide 11): embed + store. Runs once per document, ahead of time — NOT per query.

from sqlmodel import Session                        # DB session type
from models import KnowledgeChunk                   # the table we write to
from chunking import chunk_text                     # split the document first
from embeddings import embed_text                   # one embedding call per chunk


def ingest_document(source: str, text: str, db: Session) -> int:
    """Chunk one document, embed each chunk, and store chunk+vector as rows.
    Returns the number of chunks stored."""
    chunks = chunk_text(text)                        # 1. split the document into chunks
    for chunk in chunks:                             # 2. for every chunk...
        db.add(KnowledgeChunk(                       #    ...save the text + its vector as one row (staged)
            source=source,
            content=chunk,
            embedding=embed_text(chunk),             #    one embedding API call per chunk
        ))
    db.commit()                                      # 3. one commit at the end writes everything to Postgres
    return len(chunks)
