"""SEEDED DRAFT for the review exercise: it contains typical mistakes of AI-generated code. Never use it as is."""
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from . import erp, matching


class State(TypedDict, total=False):
    invoice_number: str
    route: str
    escalate: bool
    action: str
    approved: bool
    reviewer: str
    status: str
    log: list


def process(state):
    inv = erp.get_invoice(state["invoice_number"])
    log = []
    if inv is None:
        return {"status": "not_found", "log": ["not found"]}
    po = erp.get_purchase_order(inv["po_number"])
    sup = erp.get_supplier(inv["supplier_id"])
    if inv["hold_since"]:
        days = (erp.today() - erp.date.fromisoformat(inv["hold_since"])).days
    else:
        days = 0
    if not matching.within_tolerance(inv["amount"], po["amount"]):
        route = "buyer_action"
    elif sup["status"] == "blocked":
        route = "compliance_review"
    elif len(erp.find_duplicates(inv)) > 0:
        route = "reject_duplicate"
    elif not inv["received"]:
        route = "request_receipt"
    else:
        route = "release"
    escalate = days >= 10
    log.append("route " + route)
    if route == "release":
        action = "Release " + state["invoice_number"]
    elif route == "reject_duplicate":
        action = "Reject " + state["invoice_number"]
    elif route == "buyer_action":
        action = "Ask buyer about " + state["invoice_number"]
    elif route == "request_receipt":
        action = "Ask for receipt for " + state["invoice_number"]
    else:
        action = "Refer " + state["invoice_number"]
    if route == "release" or route == "reject_duplicate":
        answer = interrupt({"action": action})
        if answer["approved"]:
            status = "done"
        else:
            status = "rejected_by_reviewer"
        return {"route": route, "escalate": escalate, "action": action, "approved": answer["approved"],
                "reviewer": answer["reviewer"], "status": status, "log": log}
    return {"route": route, "escalate": escalate, "action": action, "status": "done", "log": log}


def build_graph(checkpointer=None):
    g = StateGraph(State)
    g.add_node("process", process)
    g.add_edge(START, "process")
    g.add_edge("process", END)
    return g.compile(checkpointer=checkpointer or InMemorySaver())
