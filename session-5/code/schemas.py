# API schemas for the /search endpoint (HTTP request/response contracts).

from pydantic import BaseModel, field_validator


class SearchRequest(BaseModel):                    # POST /search body
    query: str                                     # the natural-language query to search for
    top_k: int = 3                                 # how many chunks to return (default 3)

    @field_validator("query")
    @classmethod
    def query_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("query cannot be empty")
        return v


class SearchResult(BaseModel):                     # one retrieved chunk
    content: str                                   # the chunk text (this is what would go into the agent's context)
    source: str                                    # which document it came from (useful for debugging retrieval)
    similarity_score: float                        # STRETCH (slide 13): 1 - cosine_distance; 1.0 = identical meaning


class SearchResponse(BaseModel):                   # POST /search response
    query: str                                     # echoed back
    results: list[SearchResult]                    # top_k matches, nearest first
