"""The shared notebook that all agents read and write."""
from typing import TypedDict

from langgraph.config import get_stream_writer


class State(TypedDict, total=False):
    question: str
    history: list[dict]      # earlier chat messages
    # filled by the Router
    intent: str              # data, documents, both, unclear, off_topic
    search_query: str        # the question rewritten so it makes sense on its own
    machine_id: str | None
    model: str | None
    error_code: str | None
    # filled by the SQL Agent and Document Agent
    evidence: list[dict]     # [{"id", "type", "title", "content"}]
    # filled by the Answer Agent and Checker
    answer: str
    retries: int
    problem: str             # why the Checker rejected the answer


def send(event_type: str, **data):
    """Send a live update to the browser."""
    get_stream_writer()({"type": event_type, **data})
