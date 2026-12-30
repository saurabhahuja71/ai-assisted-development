"""matching — price tolerance rules from PROC-03 §2."""
from decimal import ROUND_HALF_UP, Decimal

TOLERANCE_RATE = Decimal("0.02")
TOLERANCE_CAP = Decimal("500")
CENT = Decimal("0.01")

Money = Decimal | int | float | str


def to_money(value: Money) -> Decimal:
    """Convert a number to a Decimal amount rounded to cents."""
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def price_tolerance(po_amount: Money) -> Decimal:
    """2 percent of the PO amount or 500 USD, whichever is lower (PROC-03 §2)."""
    amount = to_money(po_amount)
    if amount <= 0:
        raise ValueError("po_amount must be greater than zero")
    return min(to_money(amount * TOLERANCE_RATE), to_money(TOLERANCE_CAP))


def price_variance(invoice_amount: Money, po_amount: Money) -> Decimal:
    """How much the invoice exceeds the PO amount; negative when it is below."""
    return to_money(invoice_amount) - to_money(po_amount)


def within_tolerance(invoice_amount: Money, po_amount: Money) -> bool:
    """True when the invoice exceeds the PO by no more than the tolerance."""
    return price_variance(invoice_amount, po_amount) <= price_tolerance(po_amount)
