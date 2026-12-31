# Task: MCP server for invoice exceptions

## Goal
Publish the agent's tools to every MCP host in the company, plus one guarded action: notify a supplier.

## Context
- Read `ap_agent/tools.py`, `notify_api.py` (the REST API to call; do not change it) and `checks/check_mcp.py`.
- Use the official MCP Python SDK: `from mcp.server.fastmcp import FastMCP`. Name the instance `server`.

## Contract
- Read tools: `list_exceptions(limit 1..50)`, `check_matching(invoice_number)`, `search_policy(query)`. Return Pydantic models so that clients get an output schema.
- Write tool: `notify_supplier(invoice_number, template)`; template is RECEIPT_MISSING, PRICE_VARIANCE or DUPLICATE_INVOICE. It calls `POST /v2/notifications` with an idempotency key made from the invoice and the template.
- Read tools have `readOnlyHint=True`, the write tool `readOnlyHint=False`.
- Errors are `ToolError` texts that start with a code: NOT_FOUND, FORBIDDEN, INVALID_STATE, UPSTREAM_REJECTED or UNAVAILABLE.
- `python -m ap_agent.mcp_server` starts the server over stdio.

## Constraints
- `notify_supplier` needs `AP_ROLE=clerk`; the default is viewer. Only invoices on hold can be notified.
- URL and key come from `NOTIFY_API_URL` and `NOTIFY_API_KEY`. They never appear in a result, an error or a log.
- No free-text message parameter. No SQL, file, shell or generic HTTP tool. Timeout 5 seconds, `httpx.AsyncClient`.

## Deliver
- `ap_agent/mcp_server.py`

## Done when
- `python -m pytest -q checks/check_mcp.py` passes and `ruff check ap_agent` is clean.
