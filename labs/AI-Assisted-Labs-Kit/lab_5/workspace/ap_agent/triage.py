"""triage — deterministic routing of invoice exceptions (PROC-02, PROC-03). The model never makes this decision."""
from pydantic import BaseModel

from .schemas import Route
from .tools import NotFound, check_matching

ESCALATE_AFTER_DAYS = 10
NEEDS_APPROVAL: frozenset[Route] = frozenset({"release", "reject_duplicate"})


class Triage(BaseModel):
    """A routing decision with the facts behind it."""

    invoice_number: str
    route: Route
    escalate: bool
    policy_ref: str
    reason: str
    facts: dict


def decide_route(facts: dict) -> tuple[Route, str, str]:
    """First rule that applies wins. Returns (route, policy reference, reason)."""
    if facts["supplier_status"] == "blocked":
        return "compliance_review", "PROC-02 §3", "The supplier is blocked; open invoices go to Compliance."
    if facts["duplicate_of"]:
        return "reject_duplicate", "PROC-03 §6", f"Same PO, supplier and amount as {facts['duplicate_of'][0]}."
    if not facts["within_tolerance"]:
        return ("buyer_action", "PROC-03 §4",
                f"Variance of {facts['variance']} USD exceeds the tolerance of {facts['tolerance']} USD.")
    if not facts["goods_received"]:
        return "request_receipt", "PROC-03 §3", "No goods receipt is recorded."
    return "release", "PROC-03 §1", "Price is within tolerance and the goods are received."


def triage_invoice(invoice_number: str) -> Triage:
    """Gather the matching facts and route one invoice. Raises NotFound for an unknown invoice."""
    facts = check_matching(invoice_number)
    route, ref, reason = decide_route(facts)
    return Triage(invoice_number=invoice_number, route=route, policy_ref=ref, reason=reason, facts=facts,
                  escalate=facts["days_on_hold"] > ESCALATE_AFTER_DAYS)


__all__ = ["NEEDS_APPROVAL", "NotFound", "Triage", "decide_route", "triage_invoice"]
