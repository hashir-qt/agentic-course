# HTTP request/response contracts for the endpoints.

from pydantic import BaseModel, field_validator


class AlertRequest(BaseModel):                     # POST /alert body
    message: str                                   # the raw alert text
    session_id: str = "default"                    # which on-call conversation this belongs to

    @field_validator("message")
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("alert message cannot be empty")
        return v


class AlertResponse(BaseModel):                    # POST /alert response
    assessment: str                                # the agent's final assessment + actions taken (free text)
    session_id: str                                # echoed back
