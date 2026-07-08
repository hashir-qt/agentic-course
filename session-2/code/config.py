# Shared configuration — routes ALL session-2 examples through Gemini.
# Import this at the top of any example ("import config") and set model=config.GEMINI_MODEL
# on your Agent. No OpenAI key required.

import os                                          # to read environment variables
from dotenv import load_dotenv                     # loads variables from .env into the environment
from agents import (                               # SDK global-configuration helpers
    AsyncOpenAI,                                   # OpenAI-compatible async client (we point it at Gemini)
    set_default_openai_client,                     # makes our Gemini client the default for every Agent/Runner
    set_default_openai_api,                         # chooses which API surface the SDK calls
    set_tracing_disabled,                          # turns off OpenAI tracing uploads
)

load_dotenv()                                      # read .env so GEMINI_API_KEY is available

GEMINI_MODEL = "gemini-2.5-flash"                  # the model name to pass to each Agent(model=...)

_client = AsyncOpenAI(                             # an OpenAI-style client aimed at Gemini's endpoint
    api_key=os.getenv("GEMINI_API_KEY"),           # authenticate with the Gemini key from .env
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",  # Gemini's OpenAI-compatible URL
)

set_default_openai_client(_client)                 # every Agent/Runner now talks to Gemini by default
set_default_openai_api("chat_completions")         # Gemini supports Chat Completions, NOT the Responses API (the default)
set_tracing_disabled(True)                         # stop the SDK uploading traces to OpenAI (avoids the 401 tracing noise)
