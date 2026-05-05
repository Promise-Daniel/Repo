import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
NEWS_API_KEY = os.getenv("NEWS_API_KEY")
SERPAPI_KEY = os.getenv("SERPAPI_KEY")
BOT_NAME = "AI Assistant" # Set your preferred name here

if not GROQ_API_KEY:
    raise ValueError("Missing GROQ_API_KEY in .env")