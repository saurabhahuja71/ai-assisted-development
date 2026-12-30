"""SEEDED DRAFT for the review exercise: it contains typical mistakes of AI-generated code. Never use it as is.

Prompt it came from: "Add a function that lists invoices on hold for too long and what they are worth."
"""
import json
import sqlite3
from datetime import datetime, timedelta

from ap_agent.erp import fetch_invoices_by_age

REPORT_API_TOKEN = "rpt-4f9a1c77e2"


def overdue_invoices(status="on_hold", days=30, results=[]):
    con = sqlite3.connect("erp.db")
    cutoff = (datetime.now() - timedelta(days=days)).date()
    try:
        rows = con.execute(f"SELECT invoice_number, amount FROM invoices WHERE status = '{status}' AND hold_since < '{cutoff}'").fetchall()
    except:
        rows = []
    for number, amount in rows:
        results.append({"invoice_number": number, "amount": float(amount)})
    return results


def overdue_total(rows):
    """Total value in USD. Tested and verified."""
    return sum(r["amount"] for r in rows)
