"""Contract of ap_agent/agent.py, checked with a scripted model: no network, no cost."""
import json
import os
import subprocess
import sys
from pathlib import Path

from ap_agent.agent import run_agent
from ap_agent.testing import ScriptedLLM, text_turn, tool_turn

FINAL = json.dumps({"invoice_number": "INV-88003", "route": "buyer_action", "escalate": True,
                    "reason": "Variance 850.00 exceeds the tolerance.", "policy_refs": ["PROC-03 §2"]})
ASK = "What should happen to INV-88003?"


def test_tool_result_goes_back_and_the_decision_is_validated():
    llm = ScriptedLLM([tool_turn("check_matching", invoice_number="INV-88003"), text_turn(FINAL)])
    run = run_agent(llm, "m", ASK)
    assert run.stopped == "final" and run.decision.route == "buyer_action"
    assert "850.00" in llm.requests[1]["messages"][-1]["content"]


def test_two_calls_in_one_turn_get_two_results():
    turn = tool_turn(("check_matching", {"invoice_number": "INV-88003"}), ("search_policy", {"query": "price tolerance"}))
    run = run_agent(ScriptedLLM([turn, text_turn(FINAL)]), "m", ASK)
    assert [t["tool"] for t in run.trace] == ["check_matching", "search_policy"]
    assert all(isinstance(t["result"], str) for t in run.trace)
    assert all({"step", "tool", "arguments", "ok", "result"} <= set(t) for t in run.trace)


def test_bad_tool_calls_do_not_crash_the_loop():
    turns = [tool_turn(("check_matching", "{broken")), tool_turn("release_invoice", invoice_number="INV-88003"), text_turn(FINAL)]
    run = run_agent(ScriptedLLM(turns), "m", ASK)
    assert [t["ok"] for t in run.trace] == [False, False] and run.decision


def test_the_loop_is_bounded():
    llm = ScriptedLLM([tool_turn("list_exceptions", limit=5)], repeat_last=True)
    run = run_agent(llm, "m", ASK, max_steps=3)
    assert run.stopped == "max_steps" and run.decision is None and len(llm.requests) == 3


def test_invalid_output_is_repaired_once_then_reported():
    ok = run_agent(ScriptedLLM([text_turn("Pay it."), text_turn(FINAL)]), "m", ASK)
    bad = run_agent(ScriptedLLM([text_turn("Pay it."), text_turn("Really, pay it.")]), "m", ASK)
    assert ok.decision and bad.decision is None and bad.stopped == "invalid_output"


def test_the_model_is_told_what_was_wrong():
    no_policy = json.dumps({k: v for k, v in json.loads(FINAL).items() if k != "policy_refs"})
    llm = ScriptedLLM([text_turn(no_policy), text_turn(FINAL)])
    assert run_agent(llm, "m", ASK).decision
    last = llm.requests[1]["messages"][-1]
    assert last["role"] == "user" and "policy_refs" in last["content"]


def test_it_works_from_any_folder(tmp_path):
    root = Path(__file__).resolve().parents[1]
    code = 'from checks.check_agent import *; test_tool_result_goes_back_and_the_decision_is_validated()'
    env = {**os.environ, "PYTHONPATH": str(root)}
    run = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, env=env, capture_output=True, text=True, check=False)
    assert run.returncode == 0, "Files must be found with Path(__file__), not from the current folder: " + run.stderr[-300:]
