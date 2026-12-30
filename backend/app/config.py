"""All settings in one place. Values come from the .env file."""
import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BACKEND_DIR.parent / "plant_data"

load_dotenv(BACKEND_DIR / ".env")

LOG_DIR = Path(os.getenv("LOG_DIR", BACKEND_DIR / "logs"))

# Serve the built frontend (frontend/dist) from this same server, on the same port.
# Then no CORS and no VITE_API_URL are needed. Build first: cd frontend && npm run build
SERVE_FRONTEND = os.getenv("SERVE_FRONTEND", "false").strip().lower() in ("1", "true", "yes")
FRONTEND_DIST = Path(os.getenv("FRONTEND_DIST", BACKEND_DIR.parent / "frontend" / "dist"))

# Browser origins allowed to call the API, comma separated. The Vercel URL goes here.
# Example: https://my-app.vercel.app,http://localhost:5173
CORS_ORIGINS = [o.strip().rstrip("/") for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]
# Optional regex, e.g. https://my-app-.*\.vercel\.app to also allow Vercel preview deployments.
CORS_ORIGIN_REGEX = os.getenv("CORS_ORIGIN_REGEX", "").strip() or None

# Gemini: one main key, then up to three fallbacks. Empty ones are ignored.
GEMINI_KEYS = [
    os.getenv(name, "").strip()
    for name in ("GEMINI_API_KEY", "GEMINI_FALLBACK_KEY_1", "GEMINI_FALLBACK_KEY_2", "GEMINI_FALLBACK_KEY_3")
    if os.getenv(name, "").strip()
]
ANSWER_MODEL = os.getenv("ANSWER_MODEL", "gemini-3.8-flash")        # SQL and answers
ROUTER_MODEL = os.getenv("ROUTER_MODEL", "gemini-3.5-flash-lite")   # small, cheap job
# Used when the model above is overloaded or out of quota.
ANSWER_FALLBACK_MODEL = os.getenv("ANSWER_FALLBACK_MODEL", "gemini-3.5-flash-lite")
ROUTER_FALLBACK_MODEL = os.getenv("ROUTER_FALLBACK_MODEL", "gemini-3.1-flash-lite")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "gemini-embedding-2")
EMBEDDING_SIZE = 768

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY", "").strip()
PINECONE_INDEX = os.getenv("PINECONE_INDEX", "plant-documents")
PINECONE_NAMESPACE = "documents"

# One PostgreSQL database, given as a connection string:
#   postgresql://user:password@host:port/dbname?sslmode=require
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()

# The sample data stops here, so "last week" is measured from this moment.
DATA_NOW = os.getenv("DATA_NOW", "2026-12-13 08:00:00")


def db_connect_args() -> dict:
    """Arguments for psycopg.connect()."""
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not set. Add it to backend/.env (see .env.example).")
    # prepare_threshold=None: Neon's pooled connections (pgbouncer) don't support prepared statements.
    return {"conninfo": DATABASE_URL, "prepare_threshold": None}
