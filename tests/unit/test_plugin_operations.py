"""Unit tests for the operations plugins offer to agents (haxtheweb/issues#3524)."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest
import respx

from haxcms_mcp.client import HaxcmsClient
from haxcms_mcp.errors import ErrorCode, HaxcmsMcpError
from haxcms_mcp.services import plugin_operations as service
from tests.unit.test_maintenance import BASE, make_settings, mock_auth

pytestmark = pytest.mark.unit

SITE = f"{BASE}/_sites/demo"
OWN = "/x/api/v1/plugins/events"
MARK = {"x-hax-mcp": True}
ID = {"name": "id", "in": "path", "required": True, "schema": {"type": "string"}}

DOCUMENT: dict[str, Any] = {
    "openapi": "3.1.0",
    "paths": {
        f"{OWN}/events": {
            "get": {
                "operationId": "eventsList",
                "summary": "Events",
                "parameters": [{"name": "from", "in": "query", "schema": {"type": "string"}}],
                **MARK,
            },
            "post": {"operationId": "eventsCreate"},  # not marked
        },
        f"{OWN}/agents/events/{{id}}": {
            "put": {
                "operationId": "eventsAgentChange",
                "parameters": [ID],
                "requestBody": {"content": {"application/json": {"schema": {"type": "object"}}}},
                **MARK,
            },
            "head": {"operationId": "odd", **MARK},
        },
        # not a plugin's own address, or one that would resolve to another
        "/system/api/v1/plugins/log/entries": {"get": {"operationId": "logList", **MARK}},
        "/x/api/v1/items": {"post": {"operationId": "core", **MARK}},
        f"{OWN}/../../items": {"post": {"operationId": "up", **MARK}},
        f"{OWN}/events?x=": {"get": {"operationId": "query", **MARK}},
    },
}


def mock_contract(document: Any = DOCUMENT) -> None:
    mock_auth()
    respx.get(f"{SITE}/x/api/v1/plugins/openapi.json").mock(
        return_value=httpx.Response(200, json=document)
    )


@respx.mock
async def test_only_marked_operations_of_a_plugin_are_listed() -> None:
    mock_contract()
    async with HaxcmsClient(make_settings()) as client:
        listed = await service.list_operations(client, "demo", plugin=None)
        assert (await service.list_operations(client, "demo", plugin="other")).count == 0
    assert [(o.plugin, o.operation, o.writes) for o in listed.operations] == [
        ("events", "eventsAgentChange", True),
        ("events", "eventsList", False),
    ]
    assert listed.operations[0].params[0].required is True
    assert listed.operations[0].body == {"type": "object"}


@respx.mock
async def test_values_go_where_the_plugin_takes_them() -> None:
    mock_contract()
    read = respx.get(f"{SITE}{OWN}/events").mock(
        return_value=httpx.Response(200, json=["a list is an answer too"])
    )
    write = respx.put(url__startswith=f"{SITE}{OWN}/agents/events/").mock(
        return_value=httpx.Response(200, json={"uuid": "e1"})
    )
    async with HaxcmsClient(make_settings()) as client:
        got = await service.call_operation(
            client, "demo", "events", "eventsList", writes=False, params={"from": "2027-01-01"}
        )
        await service.call_operation(
            client,
            "demo",
            "events",
            "eventsAgentChange",
            writes=True,
            params={"id": "a/b?c"},
            body={"title": "New"},
        )
    assert got.result == ["a list is an answer too"]
    assert read.calls.last.request.url.params["from"] == "2027-01-01"
    sent = write.calls.last.request
    assert sent.url.raw_path.endswith(b"/agents/events/a%2Fb%3Fc")
    assert json.loads(sent.content) == {"title": "New"}
    assert sent.headers["X-HAXCMS-Site-Token"] == "site-tok"


@respx.mock
@pytest.mark.parametrize(
    ("operation", "writes", "params", "code", "fragment"),
    [
        # Read-Only Mode allows the read tool: a write must not get through it
        ("eventsAgentChange", False, {"id": "e1"}, "INVALID_ARGUMENT", "run_plugin_operation"),
        ("eventsList", True, {}, "INVALID_ARGUMENT", "read_plugin_operation"),
        ("eventsCreate", True, {}, "NOT_FOUND", "offers no operation"),
        ("logList", False, {}, "NOT_FOUND", "offers no operation"),
        ("eventsAgentChange", True, {}, "INVALID_ARGUMENT", "missing params: id"),
        ("eventsAgentChange", True, {"id": ".."}, "INVALID_ARGUMENT", "not a valid id"),
        ("eventsAgentChange", True, {"id": {"a": 1}}, "INVALID_ARGUMENT", "must be text"),
        ("eventsList", False, {"form": "x"}, "INVALID_ARGUMENT", "unknown params: form"),
    ],
)
async def test_calls_refused_before_the_plugin_is_reached(
    operation: str, writes: bool, params: dict[str, Any], code: str, fragment: str
) -> None:
    mock_contract()
    plugin = respx.route(url__startswith=f"{SITE}{OWN}/").mock(return_value=httpx.Response(200))
    async with HaxcmsClient(make_settings()) as client:
        with pytest.raises(HaxcmsMcpError) as excinfo:
            await service.call_operation(
                client, "demo", "events", operation, writes=writes, params=params
            )
    assert excinfo.value.code is ErrorCode[code]
    assert fragment in excinfo.value.message
    assert not plugin.called


@respx.mock
async def test_a_plugins_own_words_reach_the_agent() -> None:
    mock_contract()
    respx.put(f"{SITE}{OWN}/agents/events/e1").mock(
        return_value=httpx.Response(422, json={"error": "Agents can't set status"})
    )
    async with HaxcmsClient(make_settings()) as client:
        with pytest.raises(HaxcmsMcpError) as excinfo:
            await service.call_operation(
                client, "demo", "events", "eventsAgentChange", writes=True, params={"id": "e1"}
            )
    assert excinfo.value.message == "Agents can't set status"


@respx.mock
async def test_a_site_with_nothing_on_offers_nothing() -> None:
    mock_contract({"openapi": "3.1.0", "info": {}, "paths": {}})
    async with HaxcmsClient(make_settings()) as client:
        assert (await service.list_operations(client, "demo", plugin=None)).count == 0
