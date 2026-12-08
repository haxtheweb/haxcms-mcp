"""Unit tests for the Region record service with respx (haxtheweb/issues#3408).

Covers the list filter by region, the save body (record fields only, page resolved to its
id), replace keeping the stored order, and argument validation before any HTTP.
"""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from haxcms_mcp.client import HaxcmsClient
from haxcms_mcp.config import Settings
from haxcms_mcp.errors import ErrorCode, HaxcmsMcpError
from haxcms_mcp.services import regions as service

pytestmark = pytest.mark.unit

BASE = "http://hax.invalid"
LOGIN_URL = f"{BASE}/system/api/v1/session/login"
CONN_URL = f"{BASE}/system/api/v1/session/connection-settings"
REGIONS_URL = f"{BASE}/_sites/demo/x/api/v1/entities/region"
ITEM_URL = f"{BASE}/_sites/demo/x/api/v1/items/welcome"

APP_SETTINGS_JS = (
    "window.MicroFrontendRegistryConfig = window.MicroFrontendRegistryConfig || {};\n"
    'window.appSettings ={"token":"t","siteToken":"site-tok","userToken":"user-tok",'
    '"siteApiBasePath":"/_sites/demo/x/api"};\n'
)

RECORD = {
    "id": "region-1",
    "title": "Call us",
    "location": "regions/region-1.html",
    "order": 3,
    "metadata": {"region": "footerPrimary", "visibility": "everywhere"},
}


def make_settings() -> Settings:
    return Settings(base_url=BASE, username="envuser", password="envpass")  # type: ignore[arg-type]


def mock_auth() -> None:
    respx.post(LOGIN_URL).mock(
        return_value=httpx.Response(200, json={"status": 200, "jwt": "jwt-1"})
    )
    respx.get(CONN_URL).mock(return_value=httpx.Response(200, text=APP_SETTINGS_JS))


def envelope(data: object, status: int = 200) -> httpx.Response:
    return httpx.Response(status, json={"status": status, "data": data})


@respx.mock
async def test_list_filters_by_region() -> None:
    mock_auth()
    route = respx.get(REGIONS_URL).mock(
        return_value=envelope({"type": "region", "scope": "site", "total": 1, "items": [RECORD]})
    )
    async with HaxcmsClient(make_settings()) as client:
        result = await service.list_regions(client, "demo", "footerPrimary")
    params = route.calls.last.request.url.params
    assert params["scope"] == "site"
    assert params["filter[metadata.region]"] == "footerPrimary"
    assert result.total == 1
    record = result.records[0]
    assert record.region == "footerPrimary" and record.visibility == "everywhere"
    assert record.page is None and record.order == 3
    assert "html" not in record.model_dump()


@respx.mock
async def test_save_on_a_page_resolves_the_page_id() -> None:
    mock_auth()
    respx.get(ITEM_URL).mock(
        return_value=envelope({"id": "item-9", "title": "Welcome", "slug": "welcome"})
    )
    route = respx.post(REGIONS_URL).mock(
        return_value=envelope(
            {
                **RECORD,
                "metadata": {"region": "sidebarFirst", "visibility": "page", "page": "item-9"},
                "content": "<p>x</p>",
            },
            201,
        )
    )
    async with HaxcmsClient(make_settings()) as client:
        result = await service.save_region(
            client,
            "demo",
            title="Note",
            html="<p>x</p>",
            region="sidebarFirst",
            visibility="page",
            page="welcome",
        )
    assert json.loads(route.calls.last.request.content) == {
        "title": "Note",
        "metadata": {"region": "sidebarFirst", "visibility": "page", "page": "item-9"},
        "content": "<p>x</p>",
    }
    assert result.page == "item-9" and result.html == "<p>x</p>"


@respx.mock
async def test_replace_keeps_the_stored_order() -> None:
    mock_auth()
    respx.get(f"{REGIONS_URL}/region-1").mock(return_value=envelope(RECORD))
    route = respx.put(f"{REGIONS_URL}/region-1").mock(return_value=envelope(RECORD))
    async with HaxcmsClient(make_settings()) as client:
        await service.save_region(
            client,
            "demo",
            title="Call us now",
            html="<p>555</p>",
            region="footerPrimary",
            region_id="region-1",
        )
    body = json.loads(route.calls.last.request.content)
    assert body["order"] == 3 and body["title"] == "Call us now"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"title": "", "html": "x", "region": "header"},
        {"title": "X", "html": "x", "region": "sidebar-first"},
        {"title": "X", "html": "x", "region": "header", "visibility": "sometimes"},
        {"title": "X", "html": "x", "region": "header", "visibility": "page"},
        {"title": "X", "html": "x", "region": "header", "page": "welcome"},
    ],
)
async def test_save_refuses_bad_arguments(kwargs: dict[str, str]) -> None:
    async with HaxcmsClient(make_settings()) as client:
        with pytest.raises(HaxcmsMcpError) as raised:
            await service.save_region(client, "demo", **kwargs)  # type: ignore[arg-type]
    assert raised.value.code == ErrorCode.INVALID_ARGUMENT
