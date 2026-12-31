"""Contract of ap_agent/api.py: specs/api_contract.yaml, checked against the live app and its OpenAPI document."""
import re
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from ap_agent.api import app

SPEC = yaml.safe_load((Path(__file__).parent.parent / "specs" / "api_contract.yaml").read_text())
KEY = {"X-API-Key": "check-key"}


@pytest.fixture(autouse=True)
def client(monkeypatch):
    monkeypatch.setenv("AP_API_KEY", "check-key")
    return TestClient(app, raise_server_exceptions=False)


def triage(client, invoice, version="v1"):
    return client.post(f"/{version}/exceptions/{invoice}/triage", headers=KEY)


def test_every_operation_in_the_contract_exists_and_nothing_else():
    documented = {(m.upper(), p) for p, ops in app.openapi()["paths"].items() for m in ops}
    assert documented == {(o["method"], o["path"]) for o in SPEC["operations"]}


def test_response_fields_match_the_contract(client):
    thread = triage(client, "INV-88005").json()["thread_id"]
    for op in SPEC["operations"]:
        path = op["path"].replace("{invoice_number}", "INV-88005").replace("{thread_id}", thread)
        body = {"approved": True, "reviewer": "maria.lopez"} if "approvals" in path else None
        r = client.request(op["method"], path, headers=KEY, json=body)
        data = r.json()[0] if isinstance(r.json(), list) else r.json()
        assert (r.status_code, set(data)) == (op["ok"], set(op["fields"])), path


@pytest.mark.parametrize("headers", [{}, {"X-API-Key": "wrong"}, {"X-API-Key": ""}])
def test_key_is_required(client, headers):
    assert client.get("/v1/exceptions", headers=headers).status_code == 401


def test_no_configured_key_means_no_access(client, monkeypatch):
    monkeypatch.delenv("AP_API_KEY")
    assert client.get("/v1/exceptions", headers={"X-API-Key": ""}).status_code == 401


def test_errors_are_problem_json(client):
    unknown = client.post(f"/v1/approvals/{'0' * 32}", headers=KEY, json={"approved": True, "reviewer": "maria"})
    too_low = client.get("/v1/exceptions?limit=0", headers=KEY)
    for r, code in ((triage(client, "INV-99999"), 404), (triage(client, "abc"), 422), (too_low, 422), (unknown, 404)):
        assert r.status_code == code and r.headers["content-type"] == "application/problem+json"
        assert set(r.json()) == {"type", "title", "status", "detail"}


def test_approval_flow_and_conflict(client):
    first = triage(client, "INV-88007").json()
    url, body = f"/v1/approvals/{first['thread_id']}", {"approved": False, "reviewer": "maria.lopez"}
    assert first["status"] == "awaiting_approval"
    assert client.post(url, headers=KEY, json=body).json()["status"] == "rejected_by_reviewer"
    assert client.post(url, headers=KEY, json=body).status_code == 409


def test_money_is_a_string_with_two_decimals(client):
    amounts = [i["amount"] for i in client.get("/v1/exceptions", headers=KEY).json()]
    assert all(isinstance(a, str) and re.fullmatch(r"\d+\.\d\d", a) for a in amounts)
    assert triage(client, "INV-88003", "v2").json()["facts"]["variance"] == {"value": "850.00", "currency": "USD"}
