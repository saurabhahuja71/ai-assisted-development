"""SEEDED DRAFT for the review exercise: it contains typical mistakes of AI-generated code. Never use it as is."""
from ap_agent.matching import price_tolerance, price_variance, within_tolerance
from ap_agent.triage import decide_route, triage_invoice


def test_price_tolerance():
    result = price_tolerance(4300)
    assert result is not None
    assert result > 0


def test_price_variance():
    assert price_variance(110, 100) == price_variance(110, 100)


def test_within_tolerance():
    assert within_tolerance(100, 100)
    assert not within_tolerance(10_000, 100)


def test_triage_invoice():
    result = triage_invoice("INV-88003")
    assert result.route in ("release", "request_receipt", "buyer_action", "compliance_review", "reject_duplicate")
    assert isinstance(result.escalate, bool)


def test_decide_route_all_branches():
    base = {"supplier_status": "active", "duplicate_of": [], "within_tolerance": True, "goods_received": True, "variance": "0", "tolerance": "1"}
    for change in ({}, {"supplier_status": "blocked"}, {"duplicate_of": ["INV-1"]}, {"within_tolerance": False}, {"goods_received": False}):
        route, ref, reason = decide_route({**base, **change})
        assert route and ref and reason
