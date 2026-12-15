"""Router: checks the question and decides which path it takes."""
import re

from app import database, llm, safety
from app.state import State, send

SYSTEM = """You route questions for a manufacturing plant assistant.
Return JSON with these keys:
  intent: one of
    "data"      - numbers, counts, lists or status from the database (alarms, sensors, work orders, maintenance, staff skills)
    "documents" - how to do something, what a code means, specifications, setup or safety steps
    "both"      - troubleshooting ("why is X ...") or past faults ("has this happened before, what fixed it")
    "unclear"   - you cannot tell what is being asked, or which machine is needed and it is not in the history
    "off_topic" - nothing to do with the plant, or asks for private personal details or to change data
  search_query: the question rewritten to make sense without the chat history
  machine_id: such as "CNC-02", or null
  model: one of "HX-450" (CNC), "RS-37" (compressor), "IM-220" (moulding), "CP-80" (pump), "BC-600" (conveyor), or null
  error_code: such as "E102", or null
  clarification: if intent is "unclear", one short question to ask the user, else null
Examples:
  "How many alarms did CNC-02 raise last week?" -> data
  "How do I set up the HX-450?" -> documents
  "Why is CNC-02 vibrating?" -> both
  "What is wrong with it?" with no history -> unclear"""

INTENTS = {"data", "documents", "both", "unclear", "off_topic"}


def reply(text: str) -> dict:
    send("token", text=text)
    return {"intent": "stop", "answer": text}


def router(state: State) -> dict:
    send("step", agent="Router", text="Understanding your question")
    question = state["question"]

    refusal = safety.check_question(question)
    if refusal:
        return reply(refusal)

    history = "\n".join(f"{m['role']}: {m['text'][:500]}" for m in state.get("history", [])[-6:])
    result = llm.ask_json(f"Chat history:\n{history or '(none)'}\n\nQuestion: {question}", SYSTEM)

    intent = result.get("intent")
    if intent not in INTENTS:
        intent = "both"          # if unsure, look everywhere
    if intent == "off_topic":
        return reply("I can only help with this plant's machines, maintenance and documents, "
                     "and I can't share private personal details or change data.")
    if intent == "unclear":
        return reply(result.get("clarification") or "Which machine do you mean? For example CNC-02.")

    machine_id = str(result.get("machine_id") or "").upper() or None
    model = result.get("model") or None
    if machine_id:
        if not re.fullmatch(r"[A-Z]{3}-\d{2}", machine_id):
            machine_id = None
        else:
            model = database.machine_model(machine_id)
            if not model:
                return reply(f"I can't find a machine called {machine_id}.")

    return {
        "intent": intent,
        "search_query": result.get("search_query") or question,
        "machine_id": machine_id,
        "model": model,
        "error_code": str(result.get("error_code") or "").upper() or None,
    }
