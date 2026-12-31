"""Contract of ap_agent/schemas.py and ap_agent/tools.py."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from ap_agent.schemas import ExceptionDecision
from ap_agent.tools import TOOLS, call_tool, openai_tools

EXPECTED = {"lookup_invoice", "list_exceptions", "check_matching", "search_policy"}
GOOD = {"invoice_number": "INV-88003", "route": "buyer_action", "escalate": True, "reason": "Variance is above tolerance.",
        "policy_refs": ["PROC-03 §2"]}


def test_registry_has_exactly_the_four_read_tools():
    assert set(TOOLS) == EXPECTED


def test_every_tool_is_described_for_a_model():
    for t in openai_tools():
        f = t["function"]
        assert t["type"] == "function" and len(f["description"]) >= 40
        assert all(p.get("description") for p in f["parameters"]["properties"].values()), f["name"]
        assert f["parameters"].get("additionalProperties") is False, f["name"]


def test_matching_facts():
    facts = json.loads(call_tool("check_matching", '{"invoice_number": "INV-88003"}'))
    assert (facts["variance"], facts["tolerance"]) == ("850.00", "450.00")
    assert (facts["within_tolerance"], facts["days_on_hold"]) == (False, 14)
    assert json.loads(call_tool("check_matching", '{"invoice_number": "INV-88007"}'))["duplicate_of"] == ["INV-88001"]


@pytest.mark.parametrize(("name", "args", "code"), [
    ("lookup_invoice", '{"invoice_number": "INV-99999"}', "NOT_FOUND"),
    ("lookup_invoice", '{"invoice_number": "88003"}', "INVALID_ARGUMENT"),
    ("lookup_invoice", '{"invoice_number": "INV-88003", "force": true}', "INVALID_ARGUMENT"),
    ("lookup_invoice", "{not json", "INVALID_ARGUMENT"),
    ("list_exceptions", '{"limit": 5000}', "INVALID_ARGUMENT"),
    ("release_invoice", "{}", "UNKNOWN_TOOL")])
def test_bad_calls_return_a_coded_error(name, args, code):
    assert json.loads(call_tool(name, args))["error"]["code"] == code


def test_policy_search_returns_citations():
    hits = json.loads(call_tool("search_policy", '{"query": "price tolerance"}'))
    assert hits[0]["ref"] == "PROC-03 §2" and len(hits) <= 3
    several_words = json.loads(call_tool("search_policy", '{"query": "price variance tolerance policy"}'))
    assert several_words, "a query of several words must also find something"


@pytest.mark.parametrize("change", [{"route": "pay_now"}, {"invoice_number": "88003"}, {"policy_refs": []}, {"extra": 1}])
def test_decision_schema_rejects_bad_output(change):
    ExceptionDecision(**GOOD)
    with pytest.raises(ValidationError):
        ExceptionDecision(**{**GOOD, **change})


def test_it_works_from_any_folder(tmp_path):
    root = Path(__file__).resolve().parents[1]
    code = 'from checks.check_tools import *; test_policy_search_returns_citations()'
    env = {**os.environ, "PYTHONPATH": str(root)}
    run = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, env=env, capture_output=True, text=True, check=False)
    assert run.returncode == 0, "Files must be found with Path(__file__), not from the current folder: " + run.stderr[-300:]
