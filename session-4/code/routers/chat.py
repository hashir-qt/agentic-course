# Chat router: all conversation endpoints, backed by Postgres.
# Imports the DB session dependency, the models, the schemas, and the agent —
# each concern comes from its own module.

from fastapi import APIRouter, Depends, HTTPException  # router, DI, HTTP errors
from sqlmodel import Session, select                    # DB session type + query builder

from database import get_session                        # per-request DB session dependency
from models import Conversation, Message, ConversationSummary  # the tables
from schemas import ChatRequest, ChatResponse           # HTTP request/response contracts
from agents import Runner                              # SDK: runs the agent loop
from agent import agent, get_managed_history            # the agent + sliding-window logic

router = APIRouter(tags=["Chat"])                        # every route here shows under "Chat" in /docs


def get_conversation(db: Session, session_id: str) -> Conversation | None:
    """Look up one conversation by its session_id (or None). Used by every endpoint."""
    return db.exec(select(Conversation).where(Conversation.session_id == session_id)).first()


# ---- /chat with Postgres (deck slide 10) -----------------------------------
@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest, db: Session = Depends(get_session)):
    # 1. Find or create the conversation for this session_id
    conv = get_conversation(db, req.session_id)
    if not conv:                                   # first request for this session -> create it
        conv = Conversation(session_id=req.session_id)
        db.add(conv)
        db.commit()
        db.refresh(conv)                           # conv.id is now populated by the database

    # 2. Load message history from the DB, oldest first
    msgs = db.exec(
        select(Message)
        .where(Message.conversation_id == conv.id)
        .order_by(Message.created_at)
    ).all()

    # Apply sliding window + summarization before sending to the agent
    history, did_summarize = await get_managed_history(msgs)
    if did_summarize:                              # persist the summary so we don't regenerate it every call
        db.add(ConversationSummary(conversation_id=conv.id, content=history[0]["content"]))

    # 3. Run the agent on managed history + the new message
    input_msgs = history + [{"role": "user", "content": req.message}]
    result = await Runner.run(agent, input_msgs)   # agent doesn't know about Postgres

    # 4. Save both new messages to the DB
    db.add(Message(conversation_id=conv.id, role="user", content=req.message))
    db.add(Message(conversation_id=conv.id, role="assistant", content=result.final_output))
    db.commit()                                    # write everything staged above to disk

    return ChatResponse(reply=result.final_output, session_id=req.session_id, summarized=did_summarize)


# ---- READ one conversation -------------------------------------------------
@router.get("/history/{session_id}")
async def get_history(session_id: str, db: Session = Depends(get_session)):
    conv = get_conversation(db, session_id)
    if not conv:
        raise HTTPException(status_code=404, detail=f"No session '{session_id}'")
    msgs = db.exec(
        select(Message).where(Message.conversation_id == conv.id).order_by(Message.created_at)
    ).all()
    return {
        "session_id": session_id,
        "messages": [{"role": m.role, "content": m.content, "created_at": m.created_at} for m in msgs],
    }


# ---- READ all sessions -----------------------------------------------------
@router.get("/sessions")
async def list_sessions(db: Session = Depends(get_session)):
    convs = db.exec(select(Conversation)).all()
    return {"sessions": [c.session_id for c in convs]}


# ---- DELETE a conversation (and its messages/summaries) --------------------
@router.delete("/clear/{session_id}")
async def clear_session(session_id: str, db: Session = Depends(get_session)):
    conv = get_conversation(db, session_id)
    if not conv:
        return {"cleared": False, "session_id": session_id}
    for m in db.exec(select(Message).where(Message.conversation_id == conv.id)).all():
        db.delete(m)                               # remove child messages first (respect the foreign key)
    for s in db.exec(select(ConversationSummary).where(ConversationSummary.conversation_id == conv.id)).all():
        db.delete(s)
    db.delete(conv)                                # then the conversation itself
    db.commit()
    return {"cleared": True, "session_id": session_id}


# ---- STATS (mini-project, slide 14) ----------------------------------------
@router.get("/stats/{session_id}")
async def stats(session_id: str, db: Session = Depends(get_session)):
    conv = get_conversation(db, session_id)
    if not conv:
        raise HTTPException(status_code=404, detail=f"No session '{session_id}'")
    msgs = db.exec(select(Message).where(Message.conversation_id == conv.id)).all()
    summaries = db.exec(
        select(ConversationSummary).where(ConversationSummary.conversation_id == conv.id)
    ).all()
    total_chars = sum(len(m.content) for m in msgs)
    return {
        "session_id": session_id,
        "total_messages": len(msgs),
        "estimated_tokens": total_chars // 4,      # rough heuristic: ~4 characters per token
        "summarizations": len(summaries),
    }
