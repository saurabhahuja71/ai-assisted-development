"""Contract of ap_agent/triage.py and ap_agent/workflow.py."""
import pytest
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command

from ap_agent.triage import NEEDS_APPROVAL, decide_route, triage_invoice
from ap_agent.workflow import build_graph

EXPECTED = {"INV-88003": ("buyer_action", True), "INV-88004": ("request_receipt", False), "INV-88005": ("release", False),
            "INV-88006": ("compliance_review", False), "INV-88007": ("reject_duplicate", False),
            "INV-88008": ("buyer_action", False)}


def start(invoice, thread="t1"):
    graph, config = build_graph(), {"configurable": {"thread_id": thread}}
    return graph, config, graph.invoke({"invoice_number": invoice}, config)


@pytest.mark.parametrize(("invoice", "expected"), EXPECTED.items())
def test_routes(invoice, expected):
    result = triage_invoice(invoice)
    assert (result.route, result.escalate) == expected


def test_blocked_supplier_wins_over_every_other_rule():
    facts = {"supplier_status": "blocked", "duplicate_of": ["INV-1"], "within_tolerance": False, "goods_received": False,
             "variance": "1", "tolerance": "0"}
    assert decide_route(facts)[0] == "compliance_review"


@pytest.mark.parametrize("invoice", EXPECTED)
def test_only_release_and_reject_pause_for_a_person(invoice):
    _, _, state = start(invoice)
    assert ("__interrupt__" in state) is (EXPECTED[invoice][0] in NEEDS_APPROVAL)


@pytest.mark.parametrize(("approved", "status"), [(True, "done"), (False, "rejected_by_reviewer")])
def test_the_run_resumes_with_the_reviewers_answer(approved, status):
    graph, config, _ = start("INV-88005")
    final = graph.invoke(Command(resume={"approved": approved, "reviewer": "maria.lopez"}), config)
    assert final["status"] == status and final["reviewer"] == "maria.lopez"


def test_unknown_invoice_ends_early():
    _, _, state = start("INV-99999")
    assert state["status"] == "not_found" and "route" not in state


def test_nothing_is_recorded_before_the_approval():
    _, _, state = start("INV-88007")
    assert not any(line.startswith("record") for line in state["log"])


def test_it_is_a_real_langgraph_graph_with_one_node_per_step():
    graph = build_graph()
    assert isinstance(graph, CompiledStateGraph), "build_graph must return a compiled LangGraph StateGraph"
    assert {"gather", "decide", "draft", "approval", "record"} <= set(graph.nodes)


def test_the_person_sees_a_question_and_the_run_waits():
    graph, config, state = start("INV-88005")
    question = state["__interrupt__"][0].value
    assert isinstance(question, dict) and question, "approval must call interrupt({...}) with the facts the person needs"
    assert graph.get_state(config).next == ("approval",)


def test_the_log_grows_from_step_to_step():
    graph, config, state = start("INV-88005")
    before = list(state["log"])
    final = graph.invoke(Command(resume={"approved": True, "reviewer": "maria.lopez"}), config)
    assert before and final["log"][:len(before)] == before and any(x.startswith("record") for x in final["log"])
