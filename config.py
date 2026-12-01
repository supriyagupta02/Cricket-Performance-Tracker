import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

# Load environment variables
load_dotenv(BASE_DIR / ".env")

# AI Provider Configuration
AI_PROVIDER = os.getenv("AI_PROVIDER", "groq")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
HUGGINGFACEHUB_API_TOKEN = os.getenv("HUGGINGFACEHUB_API_TOKEN")

GROQ_MODEL = os.getenv("GROQ_MODEL")
OPENAI_MODEL = os.getenv("OPENAI_MODEL")

