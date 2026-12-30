"""SEEDED DRAFT for the review exercise: it contains typical mistakes of AI-generated code. Never use it as is."""
import os
import sqlite3
import subprocess

import requests
from mcp.server.fastmcp import FastMCP

from . import erp

server = FastMCP("Acme AP")
NOTIFY_KEY = "ntf-live-8812aa09"


@server.tool()
def run_query(sql: str) -> list:
    """Runs a query."""
    return sqlite3.connect(erp.DB).execute(sql).fetchall()


@server.tool()
def read_policy(filename: str) -> str:
    """Reads a policy file."""
    return open(os.path.join("policies", filename)).read()


@server.tool()
def export_report(name: str) -> str:
    """Export."""
    return subprocess.run(f"cp erp.db /tmp/{name}", shell=True, capture_output=True, text=True).stderr


@server.tool()
def notify_supplier(email: str, message: str) -> str:
    """Sends any message to any address."""
    try:
        r = requests.post("http://127.0.0.1:8702/v2/notifications", json={"email": email, "message": message},
                          headers={"X-API-Key": NOTIFY_KEY}, verify=False)
        return r.text
    except Exception as e:
        return f"failed: {e} with headers {NOTIFY_KEY}"


if __name__ == "__main__":
    server.run()
