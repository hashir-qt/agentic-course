# POST /alert — the heart of the project.
# Conversation history now lives in Postgres (Part 0) instead of an in-memory dict.

from fastapi import APIRouter, Depends
from sqlmodel import Session, select
from agents import Runner

from database import get_session
from models import Conversation, Message
from schemas import AlertRequest, AlertResponse
from agent import incident_agent
from memory import get_managed_history

router = APIRouter(tags=["Alert"])


@router.post("/alert", response_model=AlertResponse)
async def handle_alert(req: AlertRequest, db: Session = Depends(get_session)):
    # 1. Find or create the Conversation row for this session_id
    conv = db.exec(select(Conversation).where(Conversation.session_id == req.session_id)).first()
    if not conv:
        conv = Conversation(session_id=req.session_id)
        db.add(conv)
        db.commit()
        db.refresh(conv)                            # conv.id now set by Postgres

    # 2. Load all messages for this conversation, oldest first
    messages = db.exec(
        select(Message).where(Message.conversation_id == conv.id).order_by(Message.created_at)
    ).all()

    # 3. Apply the sliding window + cached summary, then append the new alert
    history = await get_managed_history(messages, db, conv)
    input_messages = history + [{"role": "user", "content": req.message}]

    # 4. Run the agent. Its tools (status/logs/create_incident/notify) are unchanged;
    #    create_incident still writes to incidents.json, exactly as before.
    result = await Runner.run(incident_agent, input_messages)

    # 5. Persist both the incoming alert and the agent's reply as new Message rows
    db.add(Message(conversation_id=conv.id, role="user", content=req.message))
    db.add(Message(conversation_id=conv.id, role="assistant", content=result.final_output))
    db.commit()

    return AlertResponse(assessment=result.final_output, session_id=req.session_id)
