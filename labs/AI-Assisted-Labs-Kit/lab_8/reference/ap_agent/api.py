"""api — the ap-agent as a versioned REST service.

    GET  /health                                     liveness, no key
    GET  /ready                                      readiness: ERP data and policies are available, no key
    GET  /v1/exceptions?limit=10                     invoices on hold
    POST /v1/exceptions/{invoice_number}/triage      run the workflow: completed, or awaiting_approval with a thread_id
    POST /v1/approvals/{thread_id}                   a person approves or declines the proposed action
    POST /v2/exceptions/{invoice_number}/triage      as v1, with money objects and the full matching facts
    GET  /v2/exceptions/summary                      totals for the AP supervisor

Every /v* call needs the X-API-Key header (AP_API_KEY). Errors use application/problem+json (RFC 9457).
Run:  uvicorn ap_agent.api:app --port 8010
"""
import hmac
import os
import uuid
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Path, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from langgraph.types import Command
from pydantic import BaseModel, ConfigDict, Field

from . import erp, matching
from .schemas import Route
from .summary import summarise
from .tools import POLICY_DIR
from .workflow import build_graph

InvoiceNumber = Annotated[str, Path(pattern=r"^INV-\d{5}$", description="e.g. INV-88003")]
GRAPH = build_graph()


class ApiModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ExceptionItem(ApiModel):
    invoice_number: str
    supplier_id: str
    amount: str = Field(description="USD, two decimals, as a string")
    hold_since: date | None


class TriageV1(ApiModel):
    invoice_number: str
    status: Literal["completed", "awaiting_approval"]
    route: Route
    escalate: bool
    reason: str
    thread_id: str


class Amount(ApiModel):
    value: str
    currency: Literal["USD"] = "USD"


class Facts(ApiModel):
    supplier_status: str
    variance: Amount
    tolerance: Amount
    goods_received: bool
    duplicate_of: list[str]
    days_on_hold: int


class TriageV2(ApiModel):
    invoice_number: str
    status: Literal["completed", "awaiting_approval"]
    route: Route
    escalate: bool
    reason: str
    policy_ref: str
    action: str
    facts: Facts
    thread_id: str


class SummaryV2(ApiModel):
    count: int
    total_on_hold: Amount
    by_route: dict[Route, int]
    escalated: list[str]
    needs_approval: int


class ApprovalRequest(ApiModel):
    approved: bool
    reviewer: str = Field(min_length=3, max_length=80)


class ApprovalResult(ApiModel):
    invoice_number: str
    status: Literal["done", "rejected_by_reviewer"]
    reviewer: str


def problem(status: int, title: str, detail: str) -> JSONResponse:
    return JSONResponse({"type": "about:blank", "title": title, "status": status, "detail": detail},
                        status_code=status, media_type="application/problem+json")


def require_key(x_api_key: Annotated[str, Header()] = "") -> None:
    expected = os.environ.get("AP_API_KEY", "")
    if not expected or not hmac.compare_digest(x_api_key.encode(), expected.encode()):
        raise HTTPException(401, "Missing or invalid API key")


def run_triage(invoice_number: str) -> tuple[dict, str, str]:
    """Run the workflow for one invoice. Returns (state, status, thread_id)."""
    thread_id = uuid.uuid4().hex
    state = GRAPH.invoke({"invoice_number": invoice_number}, {"configurable": {"thread_id": thread_id}})
    if state.get("status") == "not_found":
        raise HTTPException(404, state["reason"])
    return state, "awaiting_approval" if "__interrupt__" in state else "completed", thread_id


v1 = APIRouter(prefix="/v1", dependencies=[Depends(require_key)], tags=["v1"])
v2 = APIRouter(prefix="/v2", dependencies=[Depends(require_key)], tags=["v2"])


@v1.get("/exceptions")
def list_exceptions(limit: Annotated[int, Query(ge=1, le=50)] = 10) -> list[ExceptionItem]:
    return [ExceptionItem(invoice_number=i["invoice_number"], supplier_id=i["supplier_id"], hold_since=i["hold_since"],
                          amount=str(matching.to_money(i["amount"]))) for i in erp.list_invoices("on_hold", limit)]


@v1.post("/exceptions/{invoice_number}/triage")
def triage_v1(invoice_number: InvoiceNumber) -> TriageV1:
    state, status, thread_id = run_triage(invoice_number)
    return TriageV1(invoice_number=invoice_number, status=status, route=state["route"], escalate=state["escalate"],
                    reason=state["reason"], thread_id=thread_id)


@v2.post("/exceptions/{invoice_number}/triage")
def triage_v2(invoice_number: InvoiceNumber) -> TriageV2:
    state, status, thread_id = run_triage(invoice_number)
    facts = state["facts"]
    return TriageV2(
        invoice_number=invoice_number, status=status, route=state["route"], escalate=state["escalate"],
        reason=state["reason"], policy_ref=state["policy_ref"], action=state["action"], thread_id=thread_id,
        facts=Facts(variance=Amount(value=facts["variance"]), tolerance=Amount(value=facts["tolerance"]),
                    **{k: facts[k] for k in ("supplier_status", "goods_received", "duplicate_of", "days_on_hold")}))


@v2.get("/exceptions/summary")
def summary_v2() -> SummaryV2:
    data = summarise()
    return SummaryV2(**data.model_dump(exclude={"total_on_hold"}), total_on_hold=Amount(value=str(data.total_on_hold)))


@v1.post("/approvals/{thread_id}")
def approve(thread_id: Annotated[str, Path(pattern=r"^[0-9a-f]{32}$")], body: ApprovalRequest) -> ApprovalResult:
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = GRAPH.get_state(config)
    if not snapshot.values:
        raise HTTPException(404, "Unknown thread")
    if not snapshot.next:
        raise HTTPException(409, "This triage is already finished")
    state = GRAPH.invoke(Command(resume=body.model_dump()), config)
    return ApprovalResult(invoice_number=state["invoice_number"], status=state["status"], reviewer=state["reviewer"])


def create_app() -> FastAPI:
    app = FastAPI(title="ap-agent", version=os.environ.get("APP_VERSION", "dev"))

    @app.exception_handler(HTTPException)
    async def http_error(_: Request, exc: HTTPException) -> JSONResponse:
        titles = {401: "Unauthorized", 404: "Not found", 409: "Conflict", 503: "Not ready"}
        return problem(exc.status_code, titles.get(exc.status_code, "Error"), str(exc.detail))

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        detail = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())
        return problem(422, "Invalid request", detail)

    @app.get("/health", tags=["ops"])
    def health() -> dict[str, str]:
        return {"status": "ok", "version": app.version}

    @app.get("/ready", tags=["ops"])
    def ready() -> dict[str, str]:
        if not erp.list_invoices(limit=1) or not any(POLICY_DIR.glob("*.md")):
            raise HTTPException(503, "ERP data or policies are missing")
        return {"status": "ready"}

    app.include_router(v1)
    app.include_router(v2)
    return app


app = create_app()
