# Database models (deck slide 6): the actual Postgres tables.
# table=True makes each of these a REAL table, not just a Pydantic type.

from datetime import datetime                      # timestamps for rows
from typing import Optional                        # Optional[int] for auto-generated primary keys
from sqlmodel import SQLModel, Field               # base class + column config


class Conversation(SQLModel, table=True):          # one row per conversation
    id: Optional[int] = Field(default=None, primary_key=True)  # Postgres auto-generates the id
    session_id: str = Field(index=True)            # indexed for fast lookups by session
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Message(SQLModel, table=True):               # one row per message; a conversation has many
    id: Optional[int] = Field(default=None, primary_key=True)
    conversation_id: int = Field(foreign_key="conversation.id")  # links message -> conversation
    role: str                                      # "user" or "assistant"
    content: str                                   # the message text
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ConversationSummary(SQLModel, table=True):   # mini-project: store summaries instead of regenerating
    id: Optional[int] = Field(default=None, primary_key=True)
    conversation_id: int = Field(foreign_key="conversation.id", index=True)
    content: str                                   # the rolled-up summary text
    created_at: datetime = Field(default_factory=datetime.utcnow)
