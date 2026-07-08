# Session 3 · Agent as a Service — mini FastAPI app
# Combines everything from the deck into ONE runnable service:
#   POST   /chat                    -> run the agent, remembers per session_id
#   GET    /history/{session_id}    -> the conversation log for a session
#   GET    /sessions                -> list all active session IDs
#   DELETE /clear/{session_id}      -> reset one conversation
#   GET    /health                  -> liveness check
#
# Run it (from inside session-3/code):
#   uvicorn main:app --reload
# Docs at:  http://localhost:8000/docs   (interactive "Try it out" for every endpoint)

from fastapi import FastAPI, HTTPException        # FastAPI = the app; HTTPException = return proper HTTP errors
from pydantic import BaseModel, field_validator   # BaseModel = request/response schemas; validator = input checks
from agents import Agent, Runner                  # Agent = the definition; Runner = runs the agent loop
from dotenv import load_dotenv                     # loads OPENAI_API_KEY from .env

load_dotenv(override=True)                         # override=True => .env wins over any stale shell OPENAI_API_KEY

app = FastAPI(                                     # create the app (title + tag descriptions show up in /docs)
    title="Agent Chat Service",
    openapi_tags=[                                 # controls the section headers + order in /docs
        {"name": "Chat", "description": "Talk to the agent. Memory is kept per session_id."},
        {"name": "Notes", "description": "CRUD scaffold — the same pattern the chat service is built on."},
        {"name": "Health", "description": "Liveness check."},
    ],
)

agent = Agent(                                     # the same kind of agent from Session 2 (OpenAI-backed)
    name="Assistant",                              # name for tracing
    instructions="You are a helpful assistant. Be concise.",  # system prompt
)                                                  # no model= => uses the default OpenAI model


# ---- Conversation storage --------------------------------------------------
# session_id -> list of message dicts. In-memory: EVERYTHING here dies on restart.
# That limitation is the whole point — Session 4 replaces this dict with Postgres.
conversations: dict[str, list] = {}


# ---- Models ----------------------------------------------------------------
class ChatRequest(BaseModel):                      # what the client sends
    message: str                                   # the user's new message
    session_id: str = "default"                    # which conversation this belongs to (see note below)

    @field_validator("message")                    # runs before the handler; rejects bad input automatically
    @classmethod
    def message_not_empty(cls, v: str) -> str:     # v is the incoming message string
        if not v.strip():                          # empty or whitespace-only?
            raise ValueError("message cannot be empty")  # FastAPI turns this into a 422 response
        return v                                    # otherwise pass it through unchanged


class ChatResponse(BaseModel):                     # what the server returns
    reply: str                                     # the agent's reply text
    session_id: str                                # echoed back so the client knows the session
    message_count: int                             # STRETCH: how many messages are now in this conversation


# ---- Agent endpoint (CREATE a reply) ---------------------------------------
@app.post("/chat", response_model=ChatResponse, tags=["Chat"])
async def chat(request: ChatRequest):
    # 1. Load history for this session (empty list if the session is brand new)
    history = conversations.get(request.session_id, [])

    # 2. Build the input: prior history + the new user message (the context window being assembled)
    input_messages = history + [
        {"role": "user", "content": request.message}
    ]

    # 3. Run the agent. await => while this waits on the LLM, other requests get served.
    result = await Runner.run(agent, input_messages)

    # 4. Save both the user message and the agent's reply so the next request remembers them
    history.append({"role": "user", "content": request.message})
    history.append({"role": "assistant", "content": result.final_output})
    conversations[request.session_id] = history

    return ChatResponse(                           # FastAPI validates this against response_model + serializes to JSON
        reply=result.final_output,
        session_id=request.session_id,
        message_count=len(history),                # user + assistant messages accumulated so far
    )


# # ---- READ one conversation -------------------------------------------------
# @app.get("/history/{session_id}", tags=["Chat"])   # path parameter: FastAPI parses {session_id} for you
# async def get_history(session_id: str):
#     if session_id not in conversations:            # unknown session => proper 404, not a silent empty result
#         raise HTTPException(status_code=404, detail=f"No session '{session_id}'")
#     return {"session_id": session_id, "messages": conversations[session_id]}


# # ---- READ all active sessions ----------------------------------------------
# @app.get("/sessions", tags=["Chat"])
# async def list_sessions():
#     return {"sessions": list(conversations.keys())}  # just the IDs of every conversation currently in memory


# # ---- DELETE (reset) one conversation ---------------------------------------
# @app.delete("/clear/{session_id}", tags=["Chat"])
# async def clear_session(session_id: str):
#     removed = conversations.pop(session_id, None)  # remove and return it, or None if it wasn't there
#     return {"cleared": removed is not None, "session_id": session_id}  # True only if something was actually removed


# ============================================================================
# NOTES CRUD (deck slides 8-9) — the teaching scaffold for the CRUD pattern.
# Same shape as the chat endpoints above: a plain dict "database", 4 operations.
# Slide 11's point: the /chat service IS this same pattern, with conversations
# as the resource instead of notes.
# ============================================================================

class NoteRequest(BaseModel):                      # what the client sends
    content: str                                   # required field
    tag: str = "general"                           # optional field with a default


class NoteResponse(BaseModel):                     # what the server returns
    id: int                                        # note's id
    content: str                                   # note's content
    tag: str                                       # note's tag


notes_db: dict[int, dict] = {}                     # in-memory "database" — plain dict, dies on restart
next_id = 1                                        # auto-incrementing id counter


@app.post("/notes", response_model=NoteResponse, tags=["Notes"])   # CREATE
async def create_note(request: NoteRequest):
    global next_id                                 # need to mutate the module-level counter
    note = {"id": next_id, "content": request.content, "tag": request.tag}
    notes_db[next_id] = note                       # store the note
    next_id += 1                                   # bump the counter for the next note
    return note


@app.get("/notes", tags=["Notes"])                 # READ (list all)
async def list_notes():
    return list(notes_db.values())                 # every note currently stored


@app.get("/notes/{note_id}", response_model=NoteResponse, tags=["Notes"])  # READ (one) — path parameter
async def get_note(note_id: int):                  # note_id: int, FastAPI parses it from the URL automatically
    if note_id not in notes_db:                    # unknown id => proper 404 instead of a silent error dict
        raise HTTPException(status_code=404, detail=f"No note {note_id}")
    return notes_db[note_id]


@app.delete("/notes/{note_id}", tags=["Notes"])    # DELETE
async def delete_note(note_id: int):
    removed = notes_db.pop(note_id, None)          # remove it if present
    return {"deleted": removed is not None}        # True only if a note was actually there


# ---- Liveness check --------------------------------------------------------
@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok"}


# THE MOMENT (Slide 14):
#   1. Chat with the agent for 3 turns using the same session_id — it remembers.
#   2. Stop the server (Ctrl+C) and start it again.
#   3. Same session_id — it remembers nothing. The dict died with the process.
#   Session 4 fixes this with Postgres persistence.
