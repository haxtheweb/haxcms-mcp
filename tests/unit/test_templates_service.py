"""Unit tests for the saved Templates service with respx (haxtheweb/issues#3052).

Covers listing both scopes (skipping a `user` scope the host refuses), the scope riding
the query string on every method, the save body (record fields only), saving a whole Page
without its page details, rename keeping content/order/metadata, and argument validation.
"""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from haxcms_mcp.client import HaxcmsClient
from haxcms_mcp.config import Settings
from haxcms_mcp.errors import ErrorCode, HaxcmsMcpError
from haxcms_mcp.services import templates as service

pytestmark = pytest.mark.unit

BASE = "http://hax.invalid"
LOGIN_URL = f"{BASE}/system/api/v1/session/login"
CONN_URL = f"{BASE}/system/api/v1/session/connection-settings"
TEMPLATES_URL = f"{BASE}/_sites/demo/x/api/v1/entities/template"
ITEM_URL = f"{BASE}/_sites/demo/x/api/v1/items/home"

APP_SETTINGS_JS = (
    "window.MicroFrontendRegistryConfig = window.MicroFrontendRegistryConfig || {};\n"
    'window.appSettings ={"token":"t","siteToken":"site-tok","userToken":"user-tok",'
    '"siteApiBasePath":"/_sites/demo/x/api"};\n'
)


def make_settings() -> Settings:
    return Settings(base_url=BASE, username="envuser", password="envpass")  # type: ignore[arg-type]


def mock_auth() -> None:
    respx.post(LOGIN_URL).mock(
        return_value=httpx.Response(200, json={"status": 200, "jwt": "jwt-1"})
    )
    respx.get(CONN_URL).mock(return_value=httpx.Response(200, text=APP_SETTINGS_JS))


def envelope(data: object, status: int = 200) -> httpx.Response:
    return httpx.Response(status, json={"status": status, "data": data})


RECORD = {
    "id": "template-1",
    "title": "Two columns",
    "location": "templates/template-1.html",
    "order": 2,
    "metadata": {"templateType": "area", "tags": ["layout"], "designSystem": "ddd"},
}


@respx.mock
async def test_list_skips_a_user_scope_the_host_refuses() -> None:
    mock_auth()

    def answer(request: httpx.Request) -> httpx.Response:
        if request.url.params["scope"] == "user":
            return envelope({"message": "not per user", "reason": "scope-not-allowed"}, 400)
        return envelope({"type": "template", "scope": "site", "total": 1, "items": [RECORD]})

    respx.get(TEMPLATES_URL).mock(side_effect=answer)
    async with HaxcmsClient(make_settings()) as client:
        result = await service.list_templates(client, "demo")
    assert result.scopes == ["site"]
    assert result.total == 1
    template = result.templates[0]
    assert template.id == "template-1" and template.scope == "site"
    assert template.template_type == "area"
    assert template.tags == ["layout"] and template.design_system == "ddd"
    assert "html" not in template.model_dump()


@respx.mock
async def test_list_one_scope_reports_a_refusal() -> None:
    mock_auth()
    respx.get(TEMPLATES_URL).mock(
        return_value=envelope({"message": "not per user", "reason": "scope-not-allowed"}, 400)
    )
    async with HaxcmsClient(make_settings()) as client:
        with pytest.raises(HaxcmsMcpError) as raised:
            await service.list_templates(client, "demo", "user")
    assert raised.value.code == ErrorCode.INVALID_ARGUMENT


@respx.mock
async def test_save_html_sends_the_record_and_scope_in_the_address() -> None:
    mock_auth()
    route = respx.post(TEMPLATES_URL).mock(
        return_value=envelope({**RECORD, "content": "<p>x</p>"}, 201)
    )
    async with HaxcmsClient(make_settings()) as client:
        result = await service.save_template(
            client, "demo", " Two columns ", html="<p>x</p>", scope="user", description="Cols"
        )
    request = route.calls.last.request
    assert request.url.params["scope"] == "user"
    assert json.loads(request.content) == {
        "title": "Two columns",
        "metadata": {"templateType": "area", "description": "Cols"},
        "content": "<p>x</p>",
    }
    assert result.html == "<p>x</p>" and result.scope == "user"


@respx.mock
async def test_save_page_leaves_page_details_out() -> None:
    mock_auth()
    respx.get(ITEM_URL).mock(
        return_value=envelope(
            {
                "id": "item-home",
                "title": "Home",
                "slug": "home",
                "content": '<page-break title="Home"></page-break><p>One</p><p>Two</p>',
            }
        )
    )
    route = respx.post(TEMPLATES_URL).mock(return_value=envelope(RECORD, 201))
    async with HaxcmsClient(make_settings()) as client:
        await service.save_template(client, "demo", "Lesson", page="home")
    body = json.loads(route.calls.last.request.content)
    assert body["metadata"]["templateType"] == "page"
    assert "page-break" not in body["content"]
    assert "<p>One</p>" in body["content"] and "<p>Two</p>" in body["content"]


@respx.mock
async def test_rename_keeps_content_order_and_metadata() -> None:
    mock_auth()
    respx.get(f"{TEMPLATES_URL}/template-1").mock(
        return_value=envelope({**RECORD, "content": "<p>kept</p>"})
    )
    route = respx.put(f"{TEMPLATES_URL}/template-1").mock(
        return_value=envelope({**RECORD, "title": "New", "content": "<p>kept</p>"})
    )
    async with HaxcmsClient(make_settings()) as client:
        result = await service.rename_template(client, "demo", "template-1", "New", "site")
    request = route.calls.last.request
    assert request.url.params["scope"] == "site"
    assert json.loads(request.content) == {
        "title": "New",
        "order": 2,
        "metadata": RECORD["metadata"],
        "content": "<p>kept</p>",
    }
    assert result.title == "New"


@respx.mock
async def test_delete_sends_the_scope() -> None:
    mock_auth()
    route = respx.delete(f"{TEMPLATES_URL}/template-1").mock(
        return_value=envelope({"type": "template", "scope": "site", "id": "template-1"})
    )
    async with HaxcmsClient(make_settings()) as client:
        result = await service.delete_template(client, "demo", "template-1", "site")
    assert route.calls.last.request.url.params["scope"] == "site"
    assert result == {"deleted": True, "id": "template-1", "scope": "site"}


@pytest.mark.parametrize(
    "kwargs",
    [
        {"title": "", "html": "<p>x</p>"},
        {"title": "X"},
        {"title": "X", "html": "<p>x</p>", "page": "home"},
        {"title": "X", "html": "<p>x</p>", "scope": "everyone"},
        {"title": "X", "html": "<p>x</p>", "template_type": "poster"},
        {"title": "X", "html": "   "},
    ],
)
async def test_save_refuses_bad_arguments(kwargs: dict[str, str]) -> None:
    async with HaxcmsClient(make_settings()) as client:
        with pytest.raises(HaxcmsMcpError) as raised:
            await service.save_template(client, "demo", **kwargs)  # type: ignore[arg-type]
    assert raised.value.code == ErrorCode.INVALID_ARGUMENT
