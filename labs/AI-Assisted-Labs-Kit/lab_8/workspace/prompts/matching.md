# Task: price tolerance module

## Goal
Decide in code whether an invoice price is acceptable compared with its purchase order (PO).

## Context
- Read `policies/PROC-03.md`, section 2, and `AGENTS.md`.
- Accounts Payable compares the result to the cent, so floating-point money is not acceptable.

## Contract
- `price_tolerance(po_amount) -> Decimal`: 2 percent of the PO amount or 500 USD, whichever is LOWER. Raise `ValueError` when the PO amount is zero or negative.
- `price_variance(invoice_amount, po_amount) -> Decimal`: invoice minus PO. Negative when the invoice is lower.
- `within_tolerance(invoice_amount, po_amount) -> bool`: true when the variance is no more than the tolerance. Exactly at the tolerance is accepted.
- `to_money(value) -> Decimal`: rounds half up to cents. All functions accept `Decimal`, `int`, `float` or `str`.

## Constraints
- Standard library only. No I/O. No other public functions.

## Deliver
- `ap_agent/matching.py`

## Done when
- `python -m pytest -q checks/check_matching.py` passes and `ruff check ap_agent/matching.py` is clean.
- Your summary names anything in the policy that is unclear.
