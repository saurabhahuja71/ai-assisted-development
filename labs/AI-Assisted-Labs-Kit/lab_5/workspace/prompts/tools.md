# Task: typed tools and the decision schema

## Goal
Give the agent four read-only tools and a schema that its final decision must match.

## Context
- Read `ap_agent/erp.py`, `ap_agent/matching.py`, `policies/PROC-03.md` and `checks/check_tools.py`.

## Contract
- `ap_agent/schemas.py`: `Route` = release | request_receipt | buyer_action | compliance_review | reject_duplicate. `ExceptionDecision` with `invoice_number` (pattern `INV-` and 5 digits), `route`, `escalate`, `reason` (10 to 400 characters), `policy_refs` (at least one). Extra fields are forbidden.
- `ap_agent/tools.py`: a registry `TOOLS: dict[str, Tool]` with `lookup_invoice`, `list_exceptions`, `check_matching`, `search_policy`; `openai_tools()` in Chat Completions format; `call_tool(name, arguments) -> str`.
- `check_matching` returns `invoice_number, supplier_status, invoice_amount, po_amount, variance, tolerance, within_tolerance, goods_received, duplicate_of, days_on_hold`; amounts are strings. Use `erp.today()` for the date.
- `search_policy` compares the single words of the query with title and text, best match first: a query is a few words, not an exact phrase. It returns at most 3 hits `{ref, title, text}`; `ref` looks like `PROC-03 §2`.
- `call_tool` never raises for a bad call. It returns `{"error": {"code", "message", "hint"}}` with code UNKNOWN_TOOL, INVALID_ARGUMENT or NOT_FOUND.
- Raise `NotFound(LookupError)` for a missing record.

## Constraints
- Arguments are Pydantic models with `extra="forbid"`; every field has a description written for a model.
- Tool descriptions say what the tool returns and when to use it (at least 40 characters).
- No tool may change data.

## Deliver
- `ap_agent/schemas.py`
- `ap_agent/tools.py`

## Done when
- `python -m pytest -q checks/check_tools.py` passes and `ruff check ap_agent` is clean.
