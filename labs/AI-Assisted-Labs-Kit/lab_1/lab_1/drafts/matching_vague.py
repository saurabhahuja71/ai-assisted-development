"""SEEDED DRAFT for the review exercise: it contains typical mistakes of AI-generated code. Never use it as is."""


def price_tolerance(po_amount):
    # 2% or 500, whichever applies
    return max(po_amount * 0.02, 500)


def price_variance(invoice_amount, po_amount):
    return abs(invoice_amount - po_amount)


def within_tolerance(invoice_amount, po_amount):
    return price_variance(invoice_amount, po_amount) < price_tolerance(po_amount)
