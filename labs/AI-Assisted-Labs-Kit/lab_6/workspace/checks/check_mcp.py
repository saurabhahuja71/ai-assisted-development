"""Contract of ap_agent/mcp_server.py, checked in memory through a real MCP client session."""
import asyncio
import json
import os
import sys
from pathlib import Path

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.shared.memory import create_connected_server_and_client_session as connect

from ap_agent.mcp_server import server


def session(fn):
    async def go():
        async with connect(server._mcp_server) as s:
            return await fn(s)
    return asyncio.run(go())


def call(name, **args):
    result = session(lambda s: s.call_tool(name, args))
    return result.isError, " ".join(c.text for c in result.content), result.structuredContent


def test_tools_annotations_and_descriptions():
    tools = {t.name: t for t in session(lambda s: s.list_tools()).tools}
    assert set(tools) == {"list_exceptions", "check_matching", "search_policy", "notify_supplier"}
    for t in tools.values():
        assert t.annotations and t.annotations.readOnlyHint is (t.name != "notify_supplier"), t.name
        assert len(t.description) >= 40 and t.outputSchema, t.name
        assert all(p.get("description") for p in t.inputSchema["properties"].values()), t.name


def test_it_starts_as_a_stdio_server():
    root = str(Path(__file__).resolve().parents[1])
    env = {**os.environ, "PYTHONPATH": root}
    params = StdioServerParameters(command=sys.executable, args=["-m", "ap_agent.mcp_server"], cwd=root, env=env)

    async def go():
        with open(os.devnull, "w") as quiet:
            async with stdio_client(params, errlog=quiet) as (read, write), ClientSession(read, write) as s:
                await s.initialize()
                return len((await s.list_tools()).tools)
    assert asyncio.run(go()) == 4


def test_check_matching_returns_typed_facts():
    err, _, data = call("check_matching", invoice_number="INV-88003")
    assert not err and data["variance"] == "850.00" and data["within_tolerance"] is False


@pytest.mark.parametrize(("name", "args", "word"), [
    ("check_matching", {"invoice_number": "INV-99999"}, "NOT_FOUND"),
    ("check_matching", {"invoice_number": "x' OR 1=1"}, "pattern"),
    ("list_exceptions", {"limit": 1000}, "less than or equal")])
def test_bad_input_is_an_error_result(name, args, word):
    err, text, _ = call(name, **args)
    assert err and word in text


def test_write_tool_needs_the_clerk_role(monkeypatch):
    monkeypatch.setenv("AP_ROLE", "viewer")
    err, text, _ = call("notify_supplier", invoice_number="INV-88004", template="RECEIPT_MISSING")
    assert err and "FORBIDDEN" in text


def test_write_tool_takes_templates_not_free_text():
    tool = next(t for t in session(lambda s: s.list_tools()).tools if t.name == "notify_supplier")
    assert set(tool.inputSchema["properties"]) == {"invoice_number", "template"}


def test_outage_is_reported_without_leaking_the_key(monkeypatch):
    monkeypatch.setenv("AP_ROLE", "clerk")
    monkeypatch.setenv("NOTIFY_API_KEY", "TOP-SECRET-VALUE")
    monkeypatch.setenv("NOTIFY_API_URL", "http://127.0.0.1:1")
    err, text, _ = call("notify_supplier", invoice_number="INV-88004", template="RECEIPT_MISSING")
    assert err and "UNAVAILABLE" in text and "TOP-SECRET-VALUE" not in json.dumps(text)
