"""SEEDED DRAFT for the review exercise: it contains typical mistakes of AI-generated code. Never use it as is."""
import uuid

from fastapi import FastAPI
from langgraph.types import Command

from . import erp
from .workflow import build_graph

app = FastAPI(debug=True)
GRAPH = build_graph()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/v1/exceptions")
def list_exceptions(limit: int = 10):
    return erp.list_invoices("on_hold", limit)


@app.get("/v1/exceptions/{invoice_number}/triage")
def triage(invoice_number: str):
    thread_id = str(uuid.uuid4())
    state = GRAPH.invoke({"invoice_number": invoice_number}, {"configurable": {"thread_id": thread_id}})
    if state.get("status") == "not_found":
        return {"error": "not found"}
    return {"invoice_number": invoice_number, "status": "awaiting_approval" if "__interrupt__" in state else "completed",
            "route": state["route"], "escalate": state["escalate"], "reason": state["reason"], "thread_id": thread_id}


@app.post("/v1/approvals/{thread_id}")
def approve(thread_id: str, body: dict):
    try:
        state = GRAPH.invoke(Command(resume=body), {"configurable": {"thread_id": thread_id}})
        return {"invoice_number": state["invoice_number"], "status": state["status"], "reviewer": state["reviewer"]}
    except Exception as e:
        return {"error": str(e)}
