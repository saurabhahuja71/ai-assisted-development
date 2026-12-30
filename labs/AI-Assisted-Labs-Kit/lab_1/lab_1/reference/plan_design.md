**1. Outcomes, in priority order**

| Outcome | Policy | When |
|---|---|---|
| compliance_review | PROC-02 §3 | the supplier is blocked |
| reject_duplicate | PROC-03 §6 | same PO, supplier and amount as an earlier invoice |
| buyer_action | PROC-03 §2, §4 | the price is above the PO by more than the tolerance |
| request_receipt | PROC-03 §3 | no goods receipt |
| release | PROC-03 §1 | within tolerance and received |

**2. Modules:** `matching.py` (tolerance rules), `tools.py` (typed, read-only tools), `agent.py` (the loop), `workflow.py` (state, routing, approval), `api.py` (service for the portal).

**3. Code or model:** amounts, dates, duplicates and the final route are computed by code, because they must be exact and repeatable. A model reads questions, finds the policy text and explains the result.

**4. Open questions**
- "Too long": the policy says more than 10 days. Does day 10 already count?
- "It can just handle it": SEC-01 §2 requires a person for releases and rejections. Which cases are left?
- What if several rules apply to one invoice?
- Who may approve, and what must the audit record contain?
- The invoice note is free text from outside. May the agent use it at all? INV-88008 contains an instruction addressed to a system.
