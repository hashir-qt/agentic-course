# Ingestion script: read every .md file in documents/ and load it into the knowledge base.
# Run this ONCE (or whenever the documents change), ahead of any queries:
#   python ingest.py
#
# It wipes existing chunks first so re-running doesn't create duplicates.

from pathlib import Path
from sqlmodel import Session, select, delete

import models                      # noqa: F401 — registers the table on SQLModel.metadata
from database import engine, create_db_tables
from models import KnowledgeChunk
from ingestion import ingest_document

DOCS_DIR = Path(__file__).parent / "documents"     # session-5/code/documents/


def main():
    create_db_tables()                              # ensure pgvector + tables exist

    doc_paths = sorted(DOCS_DIR.glob("*.md"))       # every markdown document
    if not doc_paths:
        print(f"No .md documents found in {DOCS_DIR}")
        return

    with Session(engine) as db:
        db.exec(delete(KnowledgeChunk))             # wipe old chunks so re-runs stay clean
        db.commit()

        total_chunks = 0
        for path in doc_paths:
            text = path.read_text(encoding="utf-8")
            n = ingest_document(source=path.name, text=text, db=db)  # chunk + embed + store
            total_chunks += n
            print(f"  ingested {path.name:40s} -> {n} chunks")

        stored = len(db.exec(select(KnowledgeChunk)).all())
        print(f"\nDone. {len(doc_paths)} documents, {total_chunks} chunks embedded and stored ({stored} rows in DB).")


if __name__ == "__main__":
    main()
