# Task: exception summary for the AP supervisor

## Goal
One call that tells the supervisor how many invoices are on hold, what they are worth and what they wait for.

## Context
- The contract was extended by a person: read the new operation in `specs/api_contract.yaml`, then `ap_agent/api.py`, `ap_agent/triage.py` and `checks/check_summary.py`.

## Contract
- `ap_agent/summary.py`: `summarise() -> Summary` with `count`, `total_on_hold` (Decimal), `by_route` (every route, also when it is 0), `escalated` (invoice numbers) and `needs_approval` (a count).
- `GET /v2/exceptions/summary` in `ap_agent/api.py` returns these fields; `total_on_hold` is a money object `{value, currency}`.

## Constraints
- Reuse `triage_invoice` and `to_money`. Do not repeat a routing rule. No change to v1.

## Deliver
- `ap_agent/summary.py`
- `ap_agent/api.py`

## Done when
- `python -m pytest -q checks/check_summary.py checks/check_api.py` passes and `ruff check ap_agent` is clean.
