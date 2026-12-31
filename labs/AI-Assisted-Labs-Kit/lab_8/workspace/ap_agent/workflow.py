"""workflow — the exception workflow in LangGraph: code decides, a person approves, every step is recorded."""
import operator
from typing import Annotated, Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from .schemas import Route
from .tools import check_matching
from .triage import ESCALATE_AFTER_DAYS, NEEDS_APPROVAL, NotFound, decide_route

ACTIONS: dict[Route, str] = {
    "release": "Release {inv} for the next payment run",
    "reject_duplicate": "Reject {inv} as a duplicate",
    "buyer_action": "Ask the buyer to amend the PO or obtain a credit note for {inv}",
    "request_receipt": "Ask the receiver to record the goods receipt for {inv}",
    "compliance_review": "Refer {inv} to the Compliance team",
}


class State(TypedDict, total=False):
    invoice_number: str
    facts: dict
    route: Route
    escalate: bool
    policy_ref: str
    reason: str
    action: str
    approved: bool
    reviewer: str
    status: Literal["done", "rejected_by_reviewer", "not_found"]
    log: Annotated[list[str], operator.add]


def gather(state: State) -> State:
    try:
        return {"facts": check_matching(state["invoice_number"]), "log": ["gather: facts loaded"]}
    except NotFound as exc:
        return {"status": "not_found", "reason": str(exc), "log": ["gather: not found"]}


def decide(state: State) -> State:
    route, ref, reason = decide_route(state["facts"])
    return {"route": route, "policy_ref": ref, "reason": reason, "log": [f"decide: {route} ({ref})"],
            "escalate": state["facts"]["days_on_hold"] > ESCALATE_AFTER_DAYS}


def draft(state: State) -> State:
    action = ACTIONS[state["route"]].format(inv=state["invoice_number"])
    if state["escalate"]:
        action += "; escalate to the AP supervisor"
    return {"action": action, "log": [f"draft: {action}"]}


def approval(state: State) -> State:
    answer = interrupt({"action": state["action"], "reason": state["reason"], "policy_ref": state["policy_ref"]})
    approved, reviewer = bool(answer["approved"]), str(answer["reviewer"])
    verdict = "approved" if approved else "declined"
    return {"approved": approved, "reviewer": reviewer, "log": [f"approval: {verdict} by {reviewer}"]}


def record(state: State) -> State:
    declined = state["route"] in NEEDS_APPROVAL and not state.get("approved", False)
    status = "rejected_by_reviewer" if declined else "done"
    return {"status": status, "log": [f"record: {status}"]}


def after_gather(state: State) -> Literal["decide", "__end__"]:
    return END if state.get("status") == "not_found" else "decide"


def after_draft(state: State) -> Literal["approval", "record"]:
    return "approval" if state["route"] in NEEDS_APPROVAL else "record"


def build_graph(checkpointer=None):
    """Compile the workflow. A checkpointer is required because approval pauses the run."""
    graph = StateGraph(State)
    for node in (gather, decide, draft, approval, record):
        graph.add_node(node.__name__, node)
    graph.add_edge(START, "gather")
    graph.add_conditional_edges("gather", after_gather)
    graph.add_edge("decide", "draft")
    graph.add_conditional_edges("draft", after_draft)
    graph.add_edge("approval", "record")
    graph.add_edge("record", END)
    return graph.compile(checkpointer=checkpointer or InMemorySaver())
