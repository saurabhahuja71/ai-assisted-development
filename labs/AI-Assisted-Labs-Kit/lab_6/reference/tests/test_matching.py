"""Price tolerance (PROC-03 §2). Expected values are worked out from the policy, not from the code."""
from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from ap_agent.matching import price_tolerance, price_variance, to_money, within_tolerance

money = st.decimals(min_value="0.50", max_value="1000000", places=2)


RATE_AND_CAP = [("4300", "86.00"), ("24999.99", "500.00"), ("25000", "500.00"), ("25001", "500.00")]


@pytest.mark.parametrize(("po", "expected"), RATE_AND_CAP)
def test_price_tolerance_is_the_lower_of_rate_and_cap(po, expected):
    assert price_tolerance(po) == Decimal(expected)


@pytest.mark.parametrize("bad", ["0", "-0.01"])
def test_price_tolerance_rejects_a_non_positive_po(bad):
    with pytest.raises(ValueError, match="greater than zero"):
        price_tolerance(bad)


@pytest.mark.parametrize(("invoice", "expected"), [("4385.99", True), ("4386.00", True), ("4386.01", False)])
def test_within_tolerance_at_the_boundary(invoice, expected):
    assert within_tolerance(invoice, "4300") is expected


def test_price_variance_is_negative_below_the_po():
    assert price_variance("1200", "18400") == Decimal("-17200.00")


def test_to_money_rounds_half_up():
    assert to_money("2.675") == Decimal("2.68") and to_money(0.1 + 0.2) == Decimal("0.30")


@given(po=money)
def test_tolerance_never_exceeds_rate_or_cap(po):
    assert Decimal(0) <= price_tolerance(po) <= Decimal(500)


@given(po=money, extra=money)
def test_a_higher_invoice_is_never_more_acceptable(po, extra):
    if not within_tolerance(po, po + extra):
        raise AssertionError("an invoice below the PO must be within tolerance")
    assert within_tolerance(po + extra, po) is (extra <= price_tolerance(po))
