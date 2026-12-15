"""Document Agent: finds the relevant parts of manuals, guides, RCA reports and SOPs."""
from app.search import search
from app.state import State, send


def document_agent(state: State) -> dict:
    send("step", agent="Document Agent", text="Searching manuals and reports")
    query = state["search_query"]
    model, code = state.get("model"), state.get("error_code")

    if state["intent"] == "both":
        # Ask for manual text and past reports separately, so one cannot crowd out the other.
        chunks = (search(query, model, code, ["manual", "setup_guide", "sop"], top_n=3)
                  + search(query, model, code, ["rca_report"], top_n=3))
    else:
        chunks = search(query, model, code, top_n=5)

    documents = [{"id": f"D{n}", "type": "document", "title": f"{c['document_id']} - {c['section']}",
                  "content": c["text"]} for n, c in enumerate(chunks, 1)]
    return {"evidence": state.get("evidence", []) + documents}
