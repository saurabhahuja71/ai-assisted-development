"""Routing rules (PROC-02, PROC-03): order, boundaries and references."""
import itertools

import pytest

from ap_agent.triage import NEEDS_APPROVAL, NotFound, decide_route, triage_invoice

BASE = {"supplier_status": "active", "duplicate_of": [], "within_tolerance": True, "goods_received": True,
        "variance": "0.00", "tolerance": "86.00"}
BLOCKED, DUPLICATE = {"supplier_status": "blocked"}, {"duplicate_of": ["INV-88001"]}
VARIANCE, NO_RECEIPT = {"within_tolerance": False}, {"goods_received": False}
IN_ORDER = [(BLOCKED, "compliance_review", "PROC-02 §3"), (DUPLICATE, "reject_duplicate", "PROC-03 §6"),
            (VARIANCE, "buyer_action", "PROC-03 §4"), (NO_RECEIPT, "request_receipt", "PROC-03 §3")]


@pytest.mark.parametrize(("change", "route", "ref"), [*IN_ORDER, ({}, "release", "PROC-03 §1")])
def test_each_rule_alone(change, route, ref):
    assert decide_route({**BASE, **change})[:2] == (route, ref)


@pytest.mark.parametrize(("first", "second"), list(itertools.combinations(IN_ORDER, 2)))
def test_the_earlier_rule_wins(first, second):
    assert decide_route({**BASE, **second[0], **first[0]})[0] == first[1]


def test_a_supplier_on_hold_can_still_be_paid():
    assert decide_route({**BASE, "supplier_status": "on_hold"})[0] == "release"


@pytest.mark.parametrize(("today", "escalate"), [("2026-12-10", False), ("2026-12-11", False), ("2026-12-12", True)])
def test_escalation_starts_after_ten_full_days(monkeypatch, today, escalate):
    monkeypatch.setenv("AP_TODAY", today)
    assert triage_invoice("INV-88003").escalate is escalate


def test_unknown_invoice_raises():
    with pytest.raises(NotFound):
        triage_invoice("INV-99999")


def test_only_two_routes_need_a_person():
    assert {"release", "reject_duplicate"} == NEEDS_APPROVAL
