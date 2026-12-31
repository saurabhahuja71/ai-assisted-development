"""mcp_server — Acme AP Exceptions as an MCP server: three read tools and one guarded write tool.

Run over stdio:  python -m ap_agent.mcp_server
Environment:     NOTIFY_API_URL, NOTIFY_API_KEY (the model never sees them), AP_ROLE (viewer | clerk)
"""
import os
from typing import Annotated, Literal

import httpx
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from . import tools
from .tools import InvoiceNumber, NotFound

READ = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=True, openWorldHint=True)

Template = Literal["RECEIPT_MISSING", "PRICE_VARIANCE", "DUPLICATE_INVOICE"]

server = FastMCP("Acme AP Exceptions", instructions="Facts about invoices on hold, and templated supplier notifications.")


class InvoiceSummary(BaseModel):
    invoice_number: str
    supplier_id: str
    amount: float
    hold_since: str | None


class MatchingFacts(BaseModel):
    invoice_number: str
    supplier_status: str
    invoice_amount: str
    po_amount: str
    variance: str
    tolerance: str
    within_tolerance: bool
    goods_received: bool
    duplicate_of: list[str]
    days_on_hold: int


class PolicyHit(BaseModel):
    ref: str
    title: str
    text: str


class Notification(BaseModel):
    notification_id: str
    status: str


@server.tool(annotations=READ, description="List invoices on hold with supplier, amount in USD and hold date. "
             "Use to find which invoices need attention.")
def list_exceptions(limit: Annotated[int, Field(ge=1, le=50, description="Maximum rows")] = 10) -> list[InvoiceSummary]:
    return [InvoiceSummary(**row) for row in tools.list_exceptions(limit)]


@server.tool(annotations=READ, description="Matching facts for one invoice: supplier status, variance and tolerance in USD, "
             "goods receipt, duplicates and days on hold. Use before deciding what to do with an invoice.")
def check_matching(invoice_number: InvoiceNumber) -> MatchingFacts:
    try:
        return MatchingFacts(**tools.check_matching(invoice_number))
    except NotFound as exc:
        raise ToolError(f"NOT_FOUND: {exc}. Hint: use list_exceptions.") from exc


@server.tool(annotations=READ, description="Find accounts-payable policy sections for a topic. Returns up to 3 sections with "
             "citation references. Use before citing a policy.")
def search_policy(
    query: Annotated[str, Field(min_length=3, max_length=200, description="Topic, e.g. price tolerance")],
) -> list[PolicyHit]:
    return [PolicyHit(**hit) for hit in tools.search_policy(query)]


@server.tool(annotations=WRITE, description="Send the supplier one of three fixed templates about an invoice on hold. "
             "Safe to retry: the same invoice and template are sent once. Requires the clerk role.")
async def notify_supplier(
    invoice_number: InvoiceNumber,
    template: Annotated[Template, Field(description="Message template")],
) -> Notification:
    if os.environ.get("AP_ROLE", "viewer") != "clerk":
        raise ToolError("FORBIDDEN: sending notifications requires the clerk role.")
    try:
        invoice = tools.lookup_invoice(invoice_number)
    except NotFound as exc:
        raise ToolError(f"NOT_FOUND: {exc}. Hint: use list_exceptions.") from exc
    if invoice["status"] != "on_hold":
        raise ToolError(f"INVALID_STATE: {invoice_number} is {invoice['status']}, not on_hold.")
    return await _post_notification(invoice_number, template)


async def _post_notification(invoice_number: str, template: str) -> Notification:
    headers = {"X-API-Key": os.environ.get("NOTIFY_API_KEY", ""), "Idempotency-Key": f"{invoice_number}:{template}"}
    url = os.environ.get("NOTIFY_API_URL", "http://127.0.0.1:8702") + "/v2/notifications"
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.post(url, json={"invoice_number": invoice_number, "template": template}, headers=headers)
            response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        code = exc.response.status_code
        if code >= 500:
            raise ToolError("UNAVAILABLE: the notification service is down. Hint: retry later.") from exc
        raise ToolError(f"UPSTREAM_REJECTED: the notification service answered {code}.") from exc
    except httpx.HTTPError as exc:
        raise ToolError("UNAVAILABLE: the notification service cannot be reached. Hint: retry later.") from exc
    return Notification(**response.json())


if __name__ == "__main__":
    server.run()
