# Task: REST service for the ap-agent

## Goal
Offer the exception workflow to other systems as a versioned FastAPI service.

## Context
- `specs/api_contract.yaml` is the contract. Read it first, then `ap_agent/workflow.py` and `checks/check_api.py`.

## Contract
- Exactly the operations in the contract file, no more. Module-level `app`.
- Pydantic request and response models with `extra="forbid"`; response types are declared on every operation.
- v1 and v2 are two routers that share one function which runs the workflow. v2 adds policy_ref, action and facts.
- Errors: `application/problem+json` with type, title, status and detail. 401 key, 404 unknown, 409 finished thread, 422 invalid.

## Constraints
- `X-API-Key` is compared with `AP_API_KEY` using `hmac.compare_digest`. If `AP_API_KEY` is not set, every call is refused.
- Amounts are strings with two decimals. Never return an internal exception text.
- No debug mode, no CORS, no new dependency.

## Deliver
- `ap_agent/api.py`

## Done when
- `python -m pytest -q checks/check_api.py` passes and `ruff check ap_agent` is clean.
