"""All settings in one place. Values come from the .env file."""
import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BACKEND_DIR.parent / "plant_data"
LOG_DIR = BACKEND_DIR / "logs"

load_dotenv(BACKEND_DIR / ".env")

# Gemini: one main key, then up to three fallbacks. Empty ones are ignored.
GEMINI_KEYS = [
    os.getenv(name, "").strip()
    for name in ("GEMINI_API_KEY", "GEMINI_FALLBACK_KEY_1", "GEMINI_FALLBACK_KEY_2", "GEMINI_FALLBACK_KEY_3")
    if os.getenv(name, "").strip()
]
ANSWER_MODEL = os.getenv("ANSWER_MODEL", "gemini-3.8-flash")        # SQL and answers
ROUTER_MODEL = os.getenv("ROUTER_MODEL", "gemini-3.5-flash-lite")   # small, cheap job
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "gemini-embedding-2")
EMBEDDING_SIZE = 768

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY", "").strip()
PINECONE_INDEX = os.getenv("PINECONE_INDEX", "plant-documents")
PINECONE_NAMESPACE = "documents"

# One PostgreSQL database. The names below are the ones psycopg expects.
DATABASE = {
    "host": os.getenv("DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("DB_PORT", "5433")),
    "dbname": os.getenv("DB_NAME", "plant"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres"),
}

# The sample data stops here, so "last week" is measured from this moment.
DATA_NOW = os.getenv("DATA_NOW", "2026-12-13 08:00:00")
