"""The web API. Start with:  uvicorn app.main:app --reload"""
import json
import logging
import uuid
from datetime import datetime
from typing import Literal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app import config, safety
from app.graph import agent_graph
from app.llm import LLMUnavailable

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("api")
app = FastAPI(title="Plant Knowledge Assistant")
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_origin_regex=config.CORS_ORIGIN_REGEX,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class Message(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(max_length=20000)


class ChatRequest(BaseModel):
    question: str = Field(max_length=5000)
    history: list[Message] = Field(default=[], max_length=20)


class Feedback(BaseModel):
    request_id: str = Field(max_length=40)
    helpful: bool


def write_log(file_name: str, record: dict):
    config.LOG_DIR.mkdir(exist_ok=True)
    record = {"time": datetime.now().isoformat(timespec="seconds"), **record}
    with open(config.LOG_DIR / file_name, "a", encoding="utf-8") as file:
        file.write(json.dumps(record) + "\n")


def event(data: dict) -> str:
    """One message in the Server-Sent Events format."""
    return f"data: {json.dumps(data, default=str)}\n\n"


def run_agents(request: ChatRequest):
    request_id = uuid.uuid4().hex
    record = {"request_id": request_id, "question": safety.mask(request.question), "queries": [], "sources": [], "answer": ""}
    try:
        state = {"question": request.question, "history": [m.model_dump() for m in request.history]}
        for update in agent_graph.stream(state, stream_mode="custom", config={"recursion_limit": 15}):
            if update["type"] == "table":
                record["queries"].append(update["sql"])
            elif update["type"] == "sources":
                record["sources"] = [s["title"] for s in update["sources"]]
            elif update["type"] == "token":
                record["answer"] += update["text"]
            elif update["type"] == "reset":
                record["answer"] = ""
            yield event(update)
    except LLMUnavailable as error:
        record["error"] = str(error)
        yield event({"type": "error", "text": str(error)})
    except Exception as error:
        log.exception("Question failed")
        record["error"] = type(error).__name__
        yield event({"type": "error", "text": f"Something went wrong ({type(error).__name__}). See the backend terminal."})
    write_log("audit.jsonl", record)
    yield event({"type": "done", "request_id": request_id})


@app.post("/api/chat")
def chat(request: ChatRequest):
    return StreamingResponse(run_agents(request), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.post("/api/feedback")
def feedback(item: Feedback):
    write_log("feedback.jsonl", item.model_dump())
    return {"saved": True}


@app.get("/api/health")
def health():
    return {"gemini_keys": len(config.GEMINI_KEYS), "pinecone_key": bool(config.PINECONE_API_KEY)}


# Must come last, so the /api routes above are matched first.
if config.SERVE_FRONTEND:
    if not (config.FRONTEND_DIST / "index.html").exists():
        raise RuntimeError(f"SERVE_FRONTEND is on but {config.FRONTEND_DIST} has no build. Run: cd frontend && npm run build")
    app.mount("/", StaticFiles(directory=config.FRONTEND_DIST, html=True), name="frontend")
