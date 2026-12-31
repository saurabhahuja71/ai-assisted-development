# Task: a stateful exception workflow in LangGraph

## Goal
Route each invoice with code, not with a model, and pause for a person before a release or a rejection.

## Context
- Read `ap_agent/tools.py` (`check_matching`, `NotFound`), `ap_agent/schemas.py`, `policies/` and `checks/check_workflow.py`.

## Contract
- `ap_agent/triage.py`: `decide_route(facts) -> (route, policy_ref, reason)`; first rule wins: blocked supplier, duplicate, variance above tolerance, missing receipt, release. `triage_invoice(invoice_number) -> Triage` (Pydantic: invoice_number, route, escalate, policy_ref, reason, facts). `NEEDS_APPROVAL = {release, reject_duplicate}`. `ESCALATE_AFTER_DAYS = 10`; escalate only when days_on_hold is GREATER than 10.
- `ap_agent/workflow.py`: `build_graph(checkpointer=None)` with the nodes gather, decide, draft, approval, record. A typed `State`; `log` is appended with a reducer.
- `approval` uses `interrupt({...})` and is resumed with `Command(resume={"approved": bool, "reviewer": str})`.
- `status` is done, rejected_by_reviewer or not_found. An unknown invoice ends the run after gather.

## Constraints
- One responsibility per node. Nodes return only the keys they change. Routing lives in conditional edges.
- Nothing with a side effect may run before `interrupt()` in the same node, because the node runs again on resume.
- No model calls in this module.
- Use LangGraph itself (`StateGraph`, `interrupt`, a checkpointer). Do not write a graph class of your own to satisfy the check.

## Deliver
- `ap_agent/triage.py`
- `ap_agent/workflow.py`

## Done when
- `python -m pytest -q checks/check_workflow.py` passes and `ruff check ap_agent` is clean.
