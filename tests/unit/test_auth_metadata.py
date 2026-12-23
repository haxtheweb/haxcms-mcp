"""The protected-resource metadata names HAXcms by its exact issuer (RFC 8414 section 3.3)."""

from __future__ import annotations

import httpx
import pytest
from fastmcp import FastMCP

from haxcms_mcp.client import HaxcmsClient
from haxcms_mcp.config import Settings
from haxcms_mcp.http_auth import build_auth_provider

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("base", "issuer"),
    [
        ("https://cms.example.edu", "https://cms.example.edu"),
        ("https://cms.example.edu/", "https://cms.example.edu"),
        ("https://example.edu/haxcms", "https://example.edu/haxcms"),
    ],
)
async def test_authorization_server_has_no_added_slash(base: str, issuer: str) -> None:
    settings = Settings(
        base_url=base, http_auth="haxcms", public_url="https://mcp.example.edu", _env_file=None
    )
    app = FastMCP(auth=build_auth_provider(settings, HaxcmsClient(settings))).http_app(path="/mcp")
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="https://mcp.example.edu") as http:
        response = await http.get("/.well-known/oauth-protected-resource/mcp")
    assert response.status_code == 200
    assert response.json()["authorization_servers"] == [issuer]
