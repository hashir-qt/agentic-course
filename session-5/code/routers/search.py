# Step 5 (deck slide 12): retrieval. The standalone /search endpoint.
# Embed the query the SAME way as the chunks, then find the closest ones with pgvector.

from fastapi import APIRouter, Depends              # router + dependency injection
from sqlmodel import Session, select                # DB session + query builder

from database import get_session                    # per-request DB session
from models import KnowledgeChunk                   # the table we search
from embeddings import embed_text                   # embed the incoming query
from schemas import SearchRequest, SearchResponse, SearchResult

router = APIRouter(tags=["Search"])


@router.post("/search", response_model=SearchResponse)
def search(req: SearchRequest, db: Session = Depends(get_session)):
    # 1. Embed the query with the SAME model used at ingestion time
    query_embedding = embed_text(req.query)

    # 2. cosine_distance is pgvector's similarity operator (0 = identical, 2 = opposite)
    distance = KnowledgeChunk.embedding.cosine_distance(query_embedding)

    # 3. Select the chunk AND its distance, sort nearest-first, take the top_k
    statement = (
        select(KnowledgeChunk, distance.label("distance"))
        .order_by(distance)
        .limit(req.top_k)
    )
    rows = db.exec(statement).all()                 # list of (KnowledgeChunk, distance) tuples

    # 4. Convert distance -> similarity_score (1 = identical) and return just what matters
    results = [
        SearchResult(content=chunk.content, source=chunk.source, similarity_score=1 - dist)
        for chunk, dist in rows
    ]
    return SearchResponse(query=req.query, results=results)

# THE DARK SIDE OF RETRIEVAL (slide 12):
#   cosine_distance always returns SOMETHING, even if nothing is truly relevant.
#   Retrieval never says "I don't know" — it returns whatever's least-far.
#   Session 6 fixes this with a similarity threshold (drop results below a cutoff).
