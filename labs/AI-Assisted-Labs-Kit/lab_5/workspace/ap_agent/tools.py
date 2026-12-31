"""tools — the read-only tools the ap-agent may call, and one safe entry point to run them."""
import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from . import erp, matching

POLICY_DIR = Path(__file__).resolve().parent.parent / "policies"
SECTION = re.compile(r"^## (\d+)\. (.+?)\n(.*?)(?=^## |\Z)", re.DOTALL | re.MULTILINE)
InvoiceNumber = Annotated[str, Field(pattern=r"^INV-\d{5}$", description="Invoice number, e.g. INV-88003")]


class NotFound(LookupError):
    """The requested record does not exist."""


class InvoiceArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    invoice_number: InvoiceNumber


class ListArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    limit: Annotated[int, Field(ge=1, le=50, description="Maximum number of invoices to return")] = 10


class PolicyArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: Annotated[str, Field(min_length=3, max_length=200, description="Topic, e.g. 'price tolerance'")]


def _invoice(invoice_number: str) -> dict:
    invoice = erp.get_invoice(invoice_number)
    if invoice is None:
        raise NotFound(f"Invoice {invoice_number} does not exist")
    return invoice


def lookup_invoice(invoice_number: str) -> dict:
    return _invoice(invoice_number)


def list_exceptions(limit: int = 10) -> list[dict]:
    keys = ("invoice_number", "supplier_id", "amount", "hold_since")
    return [{k: inv[k] for k in keys} for inv in erp.list_invoices(status="on_hold", limit=limit)]


def check_matching(invoice_number: str) -> dict:
    invoice = _invoice(invoice_number)
    po = erp.get_purchase_order(invoice["po_number"])
    supplier = erp.get_supplier(invoice["supplier_id"])
    if po is None or supplier is None:
        raise NotFound(f"PO or supplier record missing for {invoice_number}")
    held = invoice["hold_since"]
    days = (erp.today() - date.fromisoformat(held)).days if held else 0
    return {
        "invoice_number": invoice_number,
        "supplier_status": supplier["status"],
        "invoice_amount": str(matching.to_money(invoice["amount"])),
        "po_amount": str(matching.to_money(po["amount"])),
        "variance": str(matching.price_variance(invoice["amount"], po["amount"])),
        "tolerance": str(matching.price_tolerance(po["amount"])),
        "within_tolerance": matching.within_tolerance(invoice["amount"], po["amount"]),
        "goods_received": invoice["received"],
        "duplicate_of": erp.find_duplicates(invoice),
        "days_on_hold": days,
    }


def search_policy(query: str) -> list[dict]:
    words = {w for w in re.findall(r"[a-z]+", query.lower()) if len(w) > 2}
    scored = []
    for path in sorted(POLICY_DIR.glob("*.md")):
        for num, title, body in SECTION.findall(path.read_text(encoding="utf-8")):
            text = " ".join(body.split())
            score = 2 * sum(w in title.lower() for w in words) + sum(w in text.lower() for w in words)
            if score:
                scored.append((score, {"ref": f"{path.stem} §{num}", "title": title, "text": text}))
    return [hit for _, hit in sorted(scored, key=lambda s: -s[0])[:3]]


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    args: type[BaseModel]
    fn: Callable[..., dict | list]


TOOLS = {
    t.name: t
    for t in (
        Tool("lookup_invoice", "Get one invoice: PO number, supplier ID, amount, status, due date and the free-text note. "
             "Use when the user names an invoice.", InvoiceArgs, lookup_invoice),
        Tool("list_exceptions", "List invoices that are currently on hold, with supplier, amount and hold date. "
             "Use when the user asks which invoices need attention.", ListArgs, list_exceptions),
        Tool("check_matching", "Compute the matching facts for one invoice: supplier status, variance and tolerance in USD, "
             "goods receipt, duplicates and days on hold. Always call this before deciding.", InvoiceArgs, check_matching),
        Tool("search_policy", "Find the accounts-payable policy sections for a topic. Returns up to 3 sections with "
             "citation references. Use before citing a policy.", PolicyArgs, search_policy),
    )
}


def openai_tools() -> list[dict]:
    """The registry in Chat Completions `tools` format."""
    return [{"type": "function", "function": {"name": t.name, "description": t.description,
                                              "parameters": t.args.model_json_schema()}} for t in TOOLS.values()]


def _error(code: str, message: str, hint: str) -> str:
    return json.dumps({"error": {"code": code, "message": message, "hint": hint}}, ensure_ascii=False)


def call_tool(name: str, arguments: str) -> str:
    """Validate and run one tool call. Always returns JSON text; never raises for a bad call."""
    tool = TOOLS.get(name)
    if tool is None:
        return _error("UNKNOWN_TOOL", f"No tool named {name}", f"Use one of: {', '.join(TOOLS)}")
    try:
        args = tool.args.model_validate_json(arguments or "{}")
        return json.dumps(tool.fn(**args.model_dump()), ensure_ascii=False)
    except ValidationError as exc:
        problems = "; ".join(f"{'.'.join(map(str, e['loc'])) or 'arguments'}: {e['msg']}" for e in exc.errors())
        return _error("INVALID_ARGUMENT", problems, "Correct the arguments and call again")
    except NotFound as exc:
        return _error("NOT_FOUND", str(exc), "Use list_exceptions to find valid invoice numbers")
