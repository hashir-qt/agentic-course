# Embeddings helper (deck slide 6): turn text into a 1536-number vector.
# CRITICAL: use the SAME model for both indexing (ingestion) and querying (search),
# or the vectors live in different spaces and comparisons become meaningless (slide 7).

from openai import OpenAI                           # sync OpenAI client (embeddings, not the agent loop)
from dotenv import load_dotenv                      # ensure OPENAI_API_KEY is loaded even if imported first

load_dotenv(override=True)

EMBEDDING_MODEL = "text-embedding-3-small"          # 1536-dim; must match Vector(1536) in models.py
client = OpenAI()                                   # reads OPENAI_API_KEY from the environment


def embed_text(text: str) -> list[float]:
    """Return the embedding vector (list of 1536 floats) for a piece of text."""
    response = client.embeddings.create(model=EMBEDDING_MODEL, input=text)
    return response.data[0].embedding
