# API schemas: what the client sends and what the server returns over HTTP.
# These are plain Pydantic models (NOT database tables) — the HTTP contract.

from pydantic import BaseModel, field_validator


class ChatRequest(BaseModel):                      # request body for POST /chat
    message: str                                   # the user's new message
    session_id: str = "default"                    # which conversation this belongs to

    @field_validator("message")                    # runs before the handler; rejects bad input as a 422
    @classmethod
    def message_not_empty(cls, v: str) -> str:
        if not v.strip():                          # empty or whitespace-only?
            raise ValueError("message cannot be empty")
        return v


class ChatResponse(BaseModel):                     # response body for POST /chat
    reply: str                                     # the agent's reply text
    session_id: str                                # echoed back so the client knows the session
    summarized: bool                               # True when the sliding window compressed old history this turn
