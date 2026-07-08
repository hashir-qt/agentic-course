from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()   # load variables from .env into the environment so OpenAI() can find OPENAI_API_KEY

client = OpenAI()   # call the class to create a client instance (reads OPENAI_API_KEY from env)

response = client.chat.completions.create(
    model="gpt-4o-mini",   # "4o" = four-oh (letter o), not "40"
    messages=[{"role": "user", "content": "say hello in three languages"}]
)

print(response.choices[0].message.content)   # choices (plural)
