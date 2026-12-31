"""Workflow pauses and the REST surface."""
import pytest
from fastapi.testclient import TestClient
from langgraph.types import Command

from ap_agent.api import app
from ap_agent.workflow import build_graph

KEY = {"X-API-Key": "test-key"}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("AP_API_KEY", "test-key")
    return TestClient(app)


def test_two_threads_do_not_share_state():
    graph = build_graph()
    a, b = ({"configurable": {"thread_id": t}} for t in "ab")
    graph.invoke({"invoice_number": "INV-88005"}, a)
    graph.invoke({"invoice_number": "INV-88007"}, b)
    done = graph.invoke(Command(resume={"approved": True, "reviewer": "maria"}), a)
    assert done["invoice_number"] == "INV-88005" and graph.get_state(b).next == ("approval",)


def test_escalation_is_part_of_the_action():
    state = build_graph().invoke({"invoice_number": "INV-88003"}, {"configurable": {"thread_id": "x"}})
    assert state["action"].endswith("escalate to the AP supervisor")


def test_health_and_ready_need_no_key(client):
    assert client.get("/health").status_code == client.get("/ready").status_code == 200


def test_list_is_limited_and_guarded(client):
    assert client.get("/v1/exceptions").status_code == 401
    assert len(client.get("/v1/exceptions?limit=2", headers=KEY).json()) == 2


def test_approval_cannot_be_used_twice(client):
    thread = client.post("/v2/exceptions/INV-88005/triage", headers=KEY).json()["thread_id"]
    body = {"approved": True, "reviewer": "maria.lopez"}
    codes = [client.post(f"/v1/approvals/{thread}", headers=KEY, json=body).status_code for _ in range(2)]
    assert codes == [200, 409]


@pytest.mark.parametrize(("path", "code"), [("/v1/exceptions/INV-99999/triage", 404), ("/v1/exceptions/88003/triage", 422)])
def test_errors(client, path, code):
    assert client.post(path, headers=KEY).status_code == code
