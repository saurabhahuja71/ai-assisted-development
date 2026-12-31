"""Contract of the supervisor summary (capstone feature). Expected values are added up by hand from the ERP data."""
from decimal import Decimal

from fastapi.testclient import TestClient

from ap_agent.api import app
from ap_agent.summary import summarise


def test_summary_counts_and_total():
    s = summarise()
    assert (s.count, s.total_on_hold, s.needs_approval) == (6, Decimal("54950.50"), 2)
    assert s.escalated == ["INV-88003"]


def test_every_route_is_listed():
    assert summarise().by_route == {"release": 1, "request_receipt": 1, "buyer_action": 2, "compliance_review": 1, "reject_duplicate": 1}


def test_a_route_without_invoices_is_zero(monkeypatch):
    monkeypatch.setattr("ap_agent.summary.erp.list_invoices", lambda *a, **k: [])
    assert set(summarise().by_route.values()) == {0} and summarise().total_on_hold == 0


def test_endpoint_needs_a_key_and_returns_money_objects(monkeypatch):
    monkeypatch.setenv("AP_API_KEY", "check-key")
    client = TestClient(app)
    assert client.get("/v2/exceptions/summary").status_code == 401
    body = client.get("/v2/exceptions/summary", headers={"X-API-Key": "check-key"}).json()
    assert body["total_on_hold"] == {"value": "54950.50", "currency": "USD"} and body["count"] == 6
