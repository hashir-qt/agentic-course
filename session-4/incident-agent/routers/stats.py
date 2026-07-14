# GET /stats/{session_id} (Part 3) — visibility into what a conversation costs.
# Also DELETE /summaries/{session_id} (stretch) — manually invalidate a cached summary.

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from database import get_session
from models import Conversation, Message, ConversationSummary

router = APIRouter(tags=["Stats"])


@router.get("/stats/{session_id}")
async def get_stats(session_id: str, db: Session = Depends(get_session)):
    conv = db.exec(select(Conversation).where(Conversation.session_id == session_id)).first()
    if not conv:
        raise HTTPException(status_code=404, detail="conversation not found")

    messages = db.exec(select(Message).where(Message.conversation_id == conv.id)).all()
    summaries = db.exec(
        select(ConversationSummary)
        .where(ConversationSummary.conversation_id == conv.id)
        .order_by(ConversationSummary.created_at.desc())
    ).all()

    # Rough token estimate: ~1.3 tokens per word, summed across every message.
    estimated_tokens = sum(len(m.content.split()) * 1.3 for m in messages)

    return {
        "session_id": session_id,
        "total_messages": len(messages),
        "estimated_tokens": round(estimated_tokens),
        "summarizations_performed": len(summaries),
        "last_summary_covers_up_to": summaries[0].covers_up_to_message_id if summaries else None,
    }


@router.delete("/summaries/{session_id}")
async def clear_summaries(session_id: str, db: Session = Depends(get_session)):
    """Stretch: drop cached summaries so the next /alert regenerates from scratch."""
    conv = db.exec(select(Conversation).where(Conversation.session_id == session_id)).first()
    if not conv:
        raise HTTPException(status_code=404, detail="conversation not found")
    rows = db.exec(select(ConversationSummary).where(ConversationSummary.conversation_id == conv.id)).all()
    for row in rows:
        db.delete(row)
    db.commit()
    return {"invalidated": len(rows), "session_id": session_id}
