# Code Block 3 · Full CRUD in FastAPI (Slide 9)
# All 4 operations. In-memory storage for now.

from fastapi import FastAPI                      # FastAPI class = the app itself
from pydantic import BaseModel                   # request/response schemas

app = FastAPI()                                  # create the app


class NoteRequest(BaseModel):                    # what the client sends
    content: str                                 # required field
    tag: str = "general"                         # optional field with a default


class NoteResponse(BaseModel):                   # what the server returns
    id: int                                      # note's id
    content: str                                 # note's content
    tag: str                                     # note's tag


notes_db: dict[int, dict] = {}                   # in-memory "database" — plain dict, dies on restart
next_id = 1                                      # auto-incrementing id counter


@app.post("/notes", response_model=NoteResponse)  # CREATE
async def create_note(request: NoteRequest):
    global next_id                               # need to mutate the module-level counter
    note = {"id": next_id, "content": request.content, "tag": request.tag}
    notes_db[next_id] = note                     # store the note
    next_id += 1                                 # bump the counter for the next note
    return note


@app.get("/notes")                               # READ (list)
async def list_notes():
    return list(notes_db.values())               # every note currently stored


@app.get("/notes/{note_id}")                     # READ (one) — path parameter
async def get_note(note_id: int):                # note_id: int, FastAPI parses it from the URL automatically
    return notes_db.get(note_id, {"error": "not found"})


@app.delete("/notes/{note_id}")                  # DELETE
async def delete_note(note_id: int):
    removed = notes_db.pop(note_id, None)        # remove it if present
    return {"deleted": removed is not None}


# WHAT TO NOTICE:
#   notes_db is a plain dict. In-memory. Dies on restart.
#   Same limitation we'll hit with agent conversations (see 04_agent_chat_service.py).
#
#   Path parameters: /notes/{note_id} + note_id: int in the function signature.
#   FastAPI parses it automatically.
#
# This is the CRUD pattern. Your agent chat endpoint is just another POST route
# following the same pattern.
#
# TERMINAL:
#   uvicorn 03_notes_crud:app --reload
#   Open http://localhost:8000/docs and try each endpoint.
