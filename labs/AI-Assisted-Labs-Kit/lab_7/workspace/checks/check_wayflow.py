"""The WayFlow flow must make the same decisions as the LangGraph workflow."""
import pytest
from wayflowcore.executors.executionstatus import FinishedStatus, UserMessageRequestStatus

from ap_agent.triage import NEEDS_APPROVAL, triage_invoice
from ap_agent.wayflow_flow import build_flow

ALL = [f"INV-8800{n}" for n in range(3, 9)]


def run(invoice, reply=None):
    chat = build_flow().start_conversation(inputs={"invoice_number": invoice})
    status = chat.execute()
    asked = isinstance(status, UserMessageRequestStatus)
    if asked and reply is not None:
        chat.append_user_message(reply)
        status = chat.execute()
    return asked, status, chat.get_last_message().content


@pytest.mark.parametrize("invoice", ALL)
def test_same_route_and_same_approval_rule(invoice):
    route = triage_invoice(invoice).route
    asked, status, text = run(invoice, "yes")
    assert asked is (route in NEEDS_APPROVAL) and isinstance(status, FinishedStatus)
    assert text == f"DONE {invoice}: {route}"


@pytest.mark.parametrize("reply", ["no", "maybe", ""])
def test_anything_but_a_clear_yes_declines(reply):
    assert run("INV-88005", reply)[2].startswith("DECLINED")


def test_unknown_invoice():
    assert run("INV-99999")[2] == "NOT_FOUND INV-99999"
