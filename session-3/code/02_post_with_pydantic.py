# Code Block 2 · POST endpoint with Pydantic (Slide 8)
# Type-safe requests and responses. Same Pydantic skill from Session 1/2, new context.

from fastapi import FastAPI                      # FastAPI class = the app itself
from pydantic import BaseModel                   # BaseModel = schema for request/response bodies

app = FastAPI()                                  # create the app


class NoteRequest(BaseModel):                    # defines what the client sends
    content: str                                 # required field
    tag: str = "general"                         # optional field with a default


class NoteResponse(BaseModel):                   # defines what the server returns
    id: int                                      # note's id
    content: str                                 # note's content
    tag: str                                     # note's tag


@app.post("/notes", response_model=NoteResponse)  # response_model validates + documents the response
async def create_note(request: NoteRequest):      # request: NoteRequest tells FastAPI to parse the JSON body
    return NoteResponse(                          # build the typed response
        id=1,                                    # hardcoded for now — no storage yet
        content=request.content,                 # echo back what the client sent
        tag=request.tag,                         # echo back the tag (or its default)
    )


# What's happening:
#   NoteRequest defines what the client sends. content is required, tag has a default.
#   NoteResponse defines what the server returns.
#   request: NoteRequest in the function signature tells FastAPI to parse the JSON body automatically.
#   If the client sends invalid data, FastAPI returns a 422 error. No manual validation.
#   response_model tells FastAPI to validate the response and document it.
#
# Same Pydantic he used for structured outputs and tool args. Same skill, new context.
