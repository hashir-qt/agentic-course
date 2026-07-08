# Code Block 1 · First FastAPI App (Slide 7)
# 4 lines to a running server.

from fastapi import FastAPI                      # FastAPI class = the app itself

app = FastAPI()                                  # FastAPI() creates the app


@app.get("/health")                              # registers a GET route at /health
async def health():                              # async def because FastAPI is async-native
    return {"status": "ok"}                      # return a dict; FastAPI auto-converts it to JSON


# TERMINAL:
#   pip install fastapi uvicorn
#   uvicorn 01_hello_world:app --reload
#   # Server starts at http://localhost:8000
#   # Docs at http://localhost:8000/docs
#
# Line by line:
#   FastAPI()              creates the app.
#   @app.get("/health")    registers a GET route at /health.
#   async def              because FastAPI is async-native.
#   return a dict          FastAPI auto-converts it to JSON.
#   uvicorn                is the server. main:app = "file main.py, object app."
#   --reload               watches for changes. Dev only.
