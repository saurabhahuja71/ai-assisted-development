"""schemas — typed contracts shared by the tools, the agent, the workflow and the API."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Route = Literal["release", "request_receipt", "buyer_action", "compliance_review", "reject_duplicate"]


class ExceptionDecision(BaseModel):
    """What should happen to an invoice on hold."""

    model_config = ConfigDict(extra="forbid")

    invoice_number: str = Field(pattern=r"^INV-\d{5}$")
    route: Route = Field(description="The next action for this invoice")
    escalate: bool = Field(description="True when the invoice has been on hold for more than 10 days")
    reason: str = Field(min_length=10, max_length=400, description="One or two sentences based on tool results")
    policy_refs: list[str] = Field(min_length=1, description="Policy sections used, e.g. 'PROC-03 §2'")
