**What it does:** recommends what should happen to supplier invoices that are on hold, based on the ERP data and the policies.

**Never change:** `checks/`, `policies/`, `specs/`, `AGENTS.md`, `.clinerules/`, `governance/` and `ap_agent/erp.py`.

**Money:** `decimal.Decimal`, through the helpers in `ap_agent/matching.py`; no float arithmetic.

**Before "done":** the contract check for the task, `ruff check ap_agent` and `bandit -q -r ap_agent -ll`.
