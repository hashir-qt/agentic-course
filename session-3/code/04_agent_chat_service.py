# Code Block 4 · The full wiring: agent + FastAPI + sessions (Slide 13)
# This is the core of Session 3. Every line maps to a concept from Session 1/2:
# Pydantic, Agent + Runner, and the context window. Nothing here is new —
# it's all wired together for the first time.

from fastapi import FastAPI                      # FastAPI class = the app itself
from pydantic import BaseModel                   # request/response schemas
from agents import Agent, Runner                 # Agent = the definition; Runner = the loop that executes it
from dotenv import load_dotenv                    # loads OPENAI_API_KEY from .env

load_dotenv()                                    # read .env so the Agent/Runner can authenticate

app = FastAPI()                                  # create the app

agent = Agent(                                   # the same kind of agent from Session 2
    name="Assistant",                            # name for tracing
    instructions="You are a helpful assistant. Be concise.",  # system prompt
)

# ---- Conversation storage ----
conversations: dict[str, list] = {}              # session_id -> list of message dicts (in-memory, dies on restart)


# ---- Models ----
class ChatRequest(BaseModel):                    # what the client sends
    message: str                                 # the user's new message
    session_id: str = "default"                  # which conversation this belongs to


class ChatResponse(BaseModel):                   # what the server returns
    reply: str                                   # the agent's reply
    session_id: str                              # echoed back so the client knows which session it is


# ---- Agent endpoint ----
@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    # 1. Load history
    history = conversations.get(request.session_id, [])   # empty list if this session_id is new

    # 2. Build input: history + new message
    input_messages = history + [
        {"role": "user", "content": request.message}
    ]

    # 3. Run the agent
    result = await Runner.run(agent, input_messages)       # await — other requests get served while this waits

    # 4. Save updated history
    history.append({"role": "user", "content": request.message})
    history.append({"role": "assistant", "content": result.final_output})
    conversations[request.session_id] = history

    return ChatResponse(
        reply=result.final_output,
        session_id=request.session_id,
    )


# Step by step:
#   1. Load the message history for this session_id from the dict.
#   2. Append the new user message. This is the full context window being assembled.
#   3. await Runner.run() with the full history. While this waits for the LLM,
#      other requests get served (FastAPI is async-native).
#   4. Save both the user message and the agent's reply. Next request will include them.
#
# THE MOMENT (Slide 14):
#   1. Chat with the agent. 3 turns. It remembers (same session_id).
#   2. Stop the server. Start it again.
#   3. Same session_id. It remembers nothing.
#   Everything stored in a Python dict dies when the process dies.
#   This is the problem Session 4 solves: Postgres persistence.
#
# TERMINAL:
#   uvicorn 04_agent_chat_service:app --reload
#   Open http://localhost:8000/docs and try /chat with a few session_id values.