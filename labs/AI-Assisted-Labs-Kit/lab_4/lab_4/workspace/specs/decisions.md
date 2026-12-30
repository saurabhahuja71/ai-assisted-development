# Design decisions for the ap-agent

1. Outcomes, first match wins: blocked supplier -> compliance_review; duplicate -> reject_duplicate; variance above tolerance -> buyer_action; no receipt -> request_receipt; otherwise -> release.
2. Amounts, tolerances, dates and the final route are computed by code. A model explains, looks up policies and talks to people.
3. "More than 10 days" means day 11 or later. The business date comes from `erp.today()`.
4. A person approves every release and every rejection.
5. The free-text note on an invoice is untrusted input.
