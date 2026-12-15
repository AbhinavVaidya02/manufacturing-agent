"""Checker: makes sure the answer points to real sources, and hides private details.

This is plain code, so it costs no API calls. It checks that citations exist, not
that every sentence is true.
"""
import re

from app import safety
from app.state import State, send

MAX_RETRIES = 1


def cited_ids(answer: str) -> set[str]:
    brackets = re.findall(r"\[([^\]]*)\]", answer)   # handles [D1] and [D1, DB2]
    return {source_id for text in brackets for source_id in re.findall(r"\b(?:DB|D)\d+\b", text)}


def checker(state: State) -> dict:
    send("step", agent="Checker", text="Checking sources")
    answer = state["answer"]
    known = {e["id"] for e in state.get("evidence", [])}
    cited = cited_ids(answer)

    problem = ""
    if not answer.startswith("Not found"):
        if not cited:
            problem = "It did not cite any source."
        elif cited - known:
            problem = f"It cited sources that do not exist: {', '.join(sorted(cited - known))}."

    retries = state.get("retries", 0)
    if problem and retries < MAX_RETRIES:
        send("reset")                       # the browser clears the rejected answer
        return {"problem": problem, "retries": retries + 1}
    if problem:
        send("warning", text="This answer could not be matched to its sources. Please verify it.")

    clean = safety.mask(answer)
    if clean != answer:
        send("reset")
        send("token", text=clean)
    return {"answer": clean, "problem": ""}
