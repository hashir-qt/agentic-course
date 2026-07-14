# Conversation-history tables (Part 0 + Part 2 of the assignment).
#
# NOTE ON TABLE NAMES: we prefix these with `incident_` so they don't collide with the
# `conversation`/`message`/`conversationsummary` tables the session-4/code demo already
# created in the same Supabase database. Same concepts, separate physical tables.

from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field


class Conversation(SQLModel, table=True):          # one row per session_id talking to the agent
    __tablename__ = "incident_conversation"
    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: str = Field(index=True)            # indexed for fast lookups
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Message(SQLModel, table=True):               # one row per message in a conversation
    __tablename__ = "incident_message"
    id: Optional[int] = Field(default=None, primary_key=True)
    conversation_id: int = Field(foreign_key="incident_conversation.id")
    role: str                                      # "user" or "assistant"
    content: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ConversationSummary(SQLModel, table=True):   # Part 2: cached summary of the "old" messages
    __tablename__ = "incident_summary"
    id: Optional[int] = Field(default=None, primary_key=True)
    conversation_id: int = Field(foreign_key="incident_conversation.id")
    summary_text: str                              # the compact bullet-point summary
    covers_up_to_message_id: int                   # the last message id included in this summary (cache key)
    created_at: datetime = Field(default_factory=datetime.utcnow)
