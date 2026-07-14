# Conversation memory: sliding window (Part 1) + cached summary (Part 2).
#
# The threshold rules, straight from the assignment:
#   - While a conversation has <= 15 messages, send the full history.
#   - Once it passes 15, keep the most recent 10 verbatim and summarize everything older
#     into a single compact message.
#   - Cache that summary: only regenerate it when NEW messages have crossed into the
#     "old" region (i.e. the boundary message id moved forward). Otherwise reuse it and
#     skip the LLM call entirely.

from sqlmodel import Session, select
from agents import Runner

from models import Message, Conversation, ConversationSummary
from agent import summarizer_agent

SUMMARY_THRESHOLD = 15                              # start summarizing once history passes this many messages
KEEP_RECENT = 10                                   # always keep this many recent messages verbatim


async def _generate_summary(old_messages: list[Message]) -> str:
    """Compress the old messages into 3-5 bullet points using the tool-less summarizer."""
    prompt = "Summarize in 3 to 5 bullet points:\n"
    for m in old_messages:
        prompt += f"{m.role}: {m.content}\n"
    result = await Runner.run(summarizer_agent, prompt)
    return result.final_output


async def get_managed_history(messages: list[Message], db: Session, conv: Conversation) -> list[dict]:
    """Return the message list to feed the agent: full history, or [summary] + recent."""
    # Short conversation: nothing to compress, send it all.
    if len(messages) <= SUMMARY_THRESHOLD:
        return [{"role": m.role, "content": m.content} for m in messages]

    old = messages[:-KEEP_RECENT]                   # everything we intend to compress
    recent = messages[-KEEP_RECENT:]                # the recent messages kept verbatim
    boundary_id = old[-1].id                        # id of the last message covered by a summary

    # --- Part 2: cache check ---
    existing = db.exec(
        select(ConversationSummary)
        .where(ConversationSummary.conversation_id == conv.id)
        .order_by(ConversationSummary.created_at.desc())
    ).first()

    if existing and existing.covers_up_to_message_id >= boundary_id:
        # The cached summary already covers all the old messages -> reuse it, no LLM call.
        summary_text = existing.summary_text
        print(f"[summary] REUSED cached summary (covers up to msg {existing.covers_up_to_message_id})")
    else:
        # New messages pushed the boundary forward (or no summary yet) -> regenerate.
        summary_text = await _generate_summary(old)
        if existing:
            existing.summary_text = summary_text
            existing.covers_up_to_message_id = boundary_id
            db.add(existing)                        # update the cached row in place
        else:
            db.add(ConversationSummary(
                conversation_id=conv.id,
                summary_text=summary_text,
                covers_up_to_message_id=boundary_id,
            ))
        db.commit()
        print(f"[summary] REGENERATED summary (now covers up to msg {boundary_id})")

    managed = [{"role": "user", "content": f"[Summary of earlier conversation]: {summary_text}"}]
    managed += [{"role": m.role, "content": m.content} for m in recent]
    return managed
