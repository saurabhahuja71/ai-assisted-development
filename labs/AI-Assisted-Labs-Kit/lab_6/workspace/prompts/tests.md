# Task: unit tests for the money rules and the routing rules

## Goal
Tests that fail when a policy rule is implemented wrongly.

## Context
- Take every expected value from `policies/PROC-02.md` and `policies/PROC-03.md`. Do not run the code to find out what it returns.
- Read `ap_agent/matching.py` and `ap_agent/triage.py` for names and types only.

## Contract
- `tests/test_matching.py`: the lower of 2 percent and 500 USD, on both sides of 25,000 USD; the exact boundary, one cent below and one cent above; a zero and a negative PO; half-up rounding; two Hypothesis properties.
- `tests/test_triage.py`: each rule alone, every pair of rules (the earlier rule wins), a supplier that is on hold but not blocked, escalation on day 9, 10 and 11 (set the date with the environment variable AP_TODAY), an unknown invoice, which routes need approval.

## Constraints
- One behaviour per test. No assertion that is always true (`is not None`, `isinstance`, comparing a call with itself).
- No network, no model, no sleep.

## Deliver
- `tests/test_matching.py`
- `tests/test_triage.py`

## Done when
- `python -m pytest -q tests/test_matching.py tests/test_triage.py` passes.
- List every rule in the policies that you could not test, and why.
