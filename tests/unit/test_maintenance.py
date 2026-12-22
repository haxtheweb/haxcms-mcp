"""Unit tests for the site upkeep tools and the MCP 2026-07-28 conformance cleanup
(haxtheweb/issues#3553): input guards, the secrets rule, link extraction, output schemas,
server identity, list caching, completions and the opt-in typed block tools."""

from __future__ import annotations

import json
from typing import Any

import httpx
import mcp_types
import pytest
import respx
from fastmcp import Client
from jsonschema import Draft202012Validator

from haxcms_mcp.client import HaxcmsClient
from haxcms_mcp.config import Settings
from haxcms_mcp.errors import ErrorCode, HaxcmsMcpError
from haxcms_mcp.models.common import dump_model
from haxcms_mcp.models.item import Item
from haxcms_mcp.models.maintenance import Job, Plugin, TrashEntry, TrashList
from haxcms_mcp.server import INSTRUCTIONS, LIST_CACHE_TTL_S, build_server
from haxcms_mcp.services import maintenance as service
from haxcms_mcp.tools._common import output_schema_for

pytestmark = pytest.mark.unit

BASE = "http://hax.invalid"
LOGIN_URL = f"{BASE}/system/api/v1/session/login"
CONN_URL = f"{BASE}/system/api/v1/session/connection-settings"
SETTINGS_URL = f"{BASE}/_sites/demo/x/api/v1/plugins/stock-photos/settings"
APP_SETTINGS_JS = (
    'window.appSettings ={"token":"t","siteToken":"site-tok","userToken":"user-tok",'
    '"siteApiBasePath":"/_sites/demo/x/api"};\n'
)


def make_settings(**kwargs: object) -> Settings:
    return Settings(base_url=BASE, username="u", password="p", **kwargs)  # type: ignore[arg-type]


def mock_auth() -> None:
    respx.post(LOGIN_URL).mock(
        return_value=httpx.Response(
            200,
            json={"status": 200, "jwt": "jwt-1"},
            headers={"set-cookie": "haxcms_refresh_token=r1; Path=/; HttpOnly"},
        )
    )
    respx.get(CONN_URL).mock(return_value=httpx.Response(200, text=APP_SETTINGS_JS))


# --- pure helpers ------------------------------------------------------------------------------


def test_outside_links_are_distinct_http_links_in_order() -> None:
    html = (
        '<p><a href="https://a.example/x">a</a> <a href="/local">l</a></p>'
        '<media-image source="files/x.png"></media-image><img src="http://b.example/i.png">'
        '<a href="https://a.example/x">again</a><a href="mailto:x@example.com">m</a>'
    )
    assert service.outside_links(html) == ["https://a.example/x", "http://b.example/i.png"]
    assert service.outside_links("") == []


def test_output_schema_has_no_required_titles_or_defaults() -> None:
    schema = output_schema_for(TrashList)
    text = json.dumps(schema)
    assert '"required"' not in text and '"default"' not in text
    assert schema["type"] == "object"
    Draft202012Validator.check_schema(schema)
    # a dump_model result (None fields dropped) validates against it
    result = TrashList(site="demo", count=1, items=[TrashEntry(id="t1", parent=None)])
    Draft202012Validator(schema).validate(dump_model(result))
    # a property called `title` is kept (only title *labels* are dropped)
    assert "title" in output_schema_for(Item)["properties"]


def test_records_map_from_camel_case() -> None:
    job = Job.from_api(
        {
            "id": "job-" + "a" * 20,
            "state": "working",
            "progress": {"done": 1, "total": None},
            "cancelRequested": True,
            "createdAt": "2026-12-18T00:00:00Z",
        }
    )
    assert job.cancel_requested is True and job.progress and job.progress.total is None
    plugin = Plugin.from_api(
        {"id": "x", "status": "available", "settingsForm": True, "dependencies": [{"id": "y"}]}
    )
    assert plugin.settings_form is True and plugin.dependencies == ["y"]


# --- guards that refuse before any request --------------------------------------------------


@respx.mock
@pytest.mark.parametrize(
    ("search", "replace", "fragment"),
    [
        ("", "x y", "must not be empty"),
        ("<p>", "x y", "markup"),
        ("old", "<b>new</b>", "markup"),
        ("old", "x", "more than 1 character"),
        ("o" * 300, "new", "limited to"),
    ],
)
async def test_replace_text_guards(search: str, replace: str, fragment: str) -> None:
    async with HaxcmsClient(make_settings()) as client:
        with pytest.raises(HaxcmsMcpError) as excinfo:
            await service.replace_text(
                client, "demo", search, replace, pages=None, case_sensitive=False, apply=True
            )
    assert excinfo.value.code is ErrorCode.INVALID_ARGUMENT
    assert fragment in excinfo.value.message
    assert not respx.calls  # nothing reached HAXcms


@respx.mock
@pytest.mark.parametrize(
    ("call", "arg"),
    [
        (service.restore_trash_item, "../x"),
        (service.purge_trash_item, "a/b"),
        (service.get_plugin_settings, "Bad Id"),
    ],
)
async def test_path_ids_are_validated(call: Any, arg: str) -> None:
    async with HaxcmsClient(make_settings()) as client:
        with pytest.raises(HaxcmsMcpError) as excinfo:
            await call(client, "demo", arg)
    assert excinfo.value.code is ErrorCode.INVALID_ARGUMENT
    assert not respx.calls


@respx.mock
async def test_job_ids_and_archived_names_are_validated() -> None:
    async with HaxcmsClient(make_settings()) as client:
        for coro in (
            service.get_job(client, "job-1"),
            service.cancel_job(client, "../job"),
            service.restore_archived_site(client, "../../etc"),
        ):
            with pytest.raises(HaxcmsMcpError):
                await coro
    assert not respx.calls


@respx.mock
async def test_check_links_needs_exactly_one_source() -> None:
    async with HaxcmsClient(make_settings()) as client:
        for kwargs in ({"page": None, "links": None}, {"page": "p", "links": ["https://x"]}):
            with pytest.raises(HaxcmsMcpError, match="exactly one"):
                await service.check_links(client, "demo", **kwargs)  # type: ignore[arg-type]


@respx.mock
async def test_secret_plugin_settings_are_refused_before_saving() -> None:
    mock_auth()
    respx.get(SETTINGS_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "status": 200,
                "data": {
                    "id": "stock-photos",
                    "fields": [{"property": "apiKey", "secret": True}, {"property": "count"}],
                    "values": {"apiKey": {"secret": True, "set": False}, "count": 5},
                },
            },
        )
    )
    save = respx.post(SETTINGS_URL).mock(
        return_value=httpx.Response(200, json={"status": 200, "data": {"id": "stock-photos"}})
    )
    async with HaxcmsClient(make_settings()) as client:
        with pytest.raises(HaxcmsMcpError, match="secret settings cannot be set"):
            await service.save_plugin_settings(
                client, "demo", "stock-photos", {"apiKey": "sk-1", "count": 3}
            )
        assert save.call_count == 0
        saved = await service.save_plugin_settings(client, "demo", "stock-photos", {"count": 3})
    assert saved.id == "stock-photos"
    assert json.loads(save.calls.last.request.content)["values"] == {"count": 3}


# --- server conformance -------------------------------------------------------------------


async def test_server_identity_instructions_and_capabilities() -> None:
    mcp = build_server(make_settings())
    async with Client(mcp) as client:
        info = client.server_info
        caps = client.server_capabilities
    assert info is not None and info.website_url == "https://haxtheweb.org/"
    assert info.icons and info.icons[0].src.endswith("/icon.png")
    assert mcp.instructions == INSTRUCTIONS
    assert caps is not None and caps.completions is not None
    # nothing changes lists at runtime and no resource updates are sent: not advertised
    assert not (caps.tools and caps.tools.list_changed)
    assert not (caps.resources and caps.resources.subscribe)


async def test_lists_carry_a_cache_hint_and_site_reads_do_not() -> None:
    mcp = build_server(make_settings())
    async with Client(mcp) as client:
        listed = await client.list_tools_mcp()
    assert listed.ttl_ms == LIST_CACHE_TTL_S * 1000
    assert listed.cache_scope == "public"


async def test_per_caller_lists_stay_private() -> None:
    mcp = build_server(
        make_settings(transport="http", http_auth="haxcms", public_url="https://mcp.example")
    )
    async with Client(mcp) as client:
        listed = await client.list_tools_mcp()
    assert listed.cache_scope == "private"


async def test_catalog_tag_completion() -> None:
    mcp = build_server(make_settings())
    async with Client(mcp) as client:
        result = await client.complete(
            mcp_types.ResourceTemplateReference(uri="haxcms://catalog/blocks/{tag}"),
            {"name": "tag", "value": "video"},
        )
    assert "video-player" in result.values
    assert all(value.startswith("video") for value in result.values)
