"""Contract of ap_agent/matching.py. Expected values come from PROC-03 §2, worked out by hand."""
from decimal import Decimal

import pytest

from ap_agent.matching import price_tolerance, price_variance, within_tolerance


@pytest.mark.parametrize(("po", "tolerance"), [("4300", "86.00"), ("22500", "450.00"), ("25000", "500.00"), ("64000", "500.00")])
def test_tolerance_is_the_lower_of_2_percent_and_500(po, tolerance):
    assert price_tolerance(Decimal(po)) == Decimal(tolerance)


def test_result_is_decimal():
    assert isinstance(price_tolerance(4300), Decimal) and isinstance(price_variance(1, 2), Decimal)


@pytest.mark.parametrize(("invoice", "ok"), [("4385.99", True), ("4386.00", True), ("4386.01", False)])
def test_exact_boundary(invoice, ok):
    assert within_tolerance(invoice, "4300") is ok


def test_invoice_below_po_is_within_tolerance():
    assert price_variance("1200", "18400") == Decimal("-17200.00")
    assert within_tolerance("1200", "18400")


@pytest.mark.parametrize("bad", [0, -5])
def test_po_amount_must_be_positive(bad):
    with pytest.raises(ValueError):
        price_tolerance(bad)
