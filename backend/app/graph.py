"""How the agents are connected. This file is the whole architecture.

    Router -> SQL Agent -> Document Agent -> Answer Agent -> Checker
              (the Router skips the agents that are not needed)
"""
from langgraph.graph import END, START, StateGraph

from app.agents.answer_agent import answer_agent
from app.agents.checker import checker
from app.agents.document_agent import document_agent
from app.agents.router import router
from app.agents.sql_agent import sql_agent
from app.state import State


def after_router(state: State) -> str:
    return {"data": "sql_agent", "both": "sql_agent", "documents": "document_agent", "stop": END}[state["intent"]]


def after_sql(state: State) -> str:
    return "document_agent" if state["intent"] == "both" else "answer_agent"


def after_checker(state: State) -> str:
    return "answer_agent" if state.get("problem") else END   # one retry at most


def build_graph():
    graph = StateGraph(State)
    graph.add_node("router", router)
    graph.add_node("sql_agent", sql_agent)
    graph.add_node("document_agent", document_agent)
    graph.add_node("answer_agent", answer_agent)
    graph.add_node("checker", checker)

    graph.add_edge(START, "router")
    graph.add_conditional_edges("router", after_router, ["sql_agent", "document_agent", END])
    graph.add_conditional_edges("sql_agent", after_sql, ["document_agent", "answer_agent"])
    graph.add_edge("document_agent", "answer_agent")
    graph.add_edge("answer_agent", "checker")
    graph.add_conditional_edges("checker", after_checker, ["answer_agent", END])
    return graph.compile()


agent_graph = build_graph()
