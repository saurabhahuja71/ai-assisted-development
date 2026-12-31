"""summary — totals for the AP supervisor, built from the same triage rules as everything else."""
from collections import Counter
from decimal import Decimal
from typing import get_args

from pydantic import BaseModel

from . import erp
from .matching import to_money
from .schemas import Route
from .triage import NEEDS_APPROVAL, triage_invoice


class Summary(BaseModel):
    count: int
    total_on_hold: Decimal
    by_route: dict[Route, int]
    escalated: list[str]
    needs_approval: int


def summarise() -> Summary:
    invoices = erp.list_invoices("on_hold", limit=1000)
    results = [triage_invoice(i["invoice_number"]) for i in invoices]
    routes = Counter(r.route for r in results)
    return Summary(
        count=len(results),
        total_on_hold=sum((to_money(i["amount"]) for i in invoices), Decimal(0)),
        by_route={route: routes[route] for route in get_args(Route)},
        escalated=[r.invoice_number for r in results if r.escalate],
        needs_approval=sum(routes[route] for route in NEEDS_APPROVAL))
