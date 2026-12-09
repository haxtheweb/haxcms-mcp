"""Unit tests for the theme settings service with respx (haxtheweb/issues#3467).

Covers the Site's theme (from site.json) as the default, the save body (`{values}` only), a
refused value surfacing as an error, and argument checks before any HTTP.
"""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from haxcms_mcp.client import HaxcmsClient
from haxcms_mcp.config import Settings
from haxcms_mcp.errors import ErrorCode, HaxcmsMcpError
from haxcms_mcp.services import theme_settings as service

pytestmark = pytest.mark.unit

BASE = "http://hax.invalid"
LOGIN_URL = f"{BASE}/system/api/v1/session/login"
CONN_URL = f"{BASE}/system/api/v1/session/connection-settings"
MANIFEST_URL = f"{BASE}/_sites/demo/site.json"
SETTINGS_URL = f"{BASE}/_sites/demo/x/api/v1/themes/geo-theme/settings"

APP_SETTINGS_JS = (
    "window.MicroFrontendRegistryConfig = window.MicroFrontendRegistryConfig || {};\n"
    'window.appSettings ={"token":"t","siteToken":"site-tok","userToken":"user-tok",'
    '"siteApiBasePath":"/_sites/demo/x/api"};\n'
)

VIEW = {
    "theme": "geo-theme",
    "fields": [
        {"property": "tagline", "title": "Tagline", "inputMethod": "textfield"},
        {
            "property": "wonk",
            "title": "Wonk",
            "inputMethod": "select",
            "options": {"mild": "Mild", "wild": "Wild"},
        },
    ],
    "values": {"tagline": "Hello", "wonk": "mild"},
    "saved": False,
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
async def test_get_defaults_to_the_sites_theme() -> None:
    mock_auth()
    # the Site's theme as site.json names it (a Site's own theme isn't in the registry)
    respx.get(MANIFEST_URL).mock(
        return_value=httpx.Response(200, json={"metadata": {"theme": {"element": "geo-theme"}}})
    )
    respx.get(SETTINGS_URL).mock(return_value=envelope(VIEW))
    async with HaxcmsClient(make_settings()) as client:
        result = await service.get_theme_settings(client, "demo")
    assert result.theme == "geo-theme"
    assert [f.property for f in result.fields] == ["tagline", "wonk"]
    assert result.fields[1].input_method == "select"
    assert result.fields[1].options == {"mild": "Mild", "wild": "Wild"}
    assert result.values == {"tagline": "Hello", "wonk": "mild"}
    assert result.saved is False


@respx.mock
async def test_save_sends_only_the_values() -> None:
    mock_auth()
    saved = dict(VIEW, values={"tagline": "Hi", "wonk": "mild"}, saved=True)
    route = respx.post(SETTINGS_URL).mock(return_value=envelope(saved))
    async with HaxcmsClient(make_settings()) as client:
        result = await service.save_theme_settings(
            client, "demo", {"tagline": "Hi"}, theme="geo-theme"
        )
    assert json.loads(route.calls.last.request.content) == {"values": {"tagline": "Hi"}}
    assert route.calls.last.request.headers.get("x-haxcms-site-token") == "site-tok"
    assert result.values["tagline"] == "Hi" and result.saved is True


@respx.mock
async def test_a_refused_value_is_an_error() -> None:
    mock_auth()
    respx.post(SETTINGS_URL).mock(
        return_value=envelope(
            {"message": '"apiKey" is not a setting of this theme', "reason": "unknown-setting"},
            400,
        )
    )
    async with HaxcmsClient(make_settings()) as client:
        with pytest.raises(HaxcmsMcpError) as raised:
            await service.save_theme_settings(client, "demo", {"apiKey": "k"}, theme="geo-theme")
    assert raised.value.code == ErrorCode.INVALID_ARGUMENT


async def test_arguments_are_checked_before_any_request() -> None:
    async with HaxcmsClient(make_settings()) as client:
        with pytest.raises(HaxcmsMcpError) as bad_theme:
            await service.get_theme_settings(client, "demo", "../clean-one")
        with pytest.raises(HaxcmsMcpError) as no_values:
            await service.save_theme_settings(client, "demo", {}, theme="geo-theme")
    assert bad_theme.value.code == ErrorCode.INVALID_ARGUMENT
    assert no_values.value.code == ErrorCode.INVALID_ARGUMENT
