"""Saved Template tools against the live instance (haxtheweb/issues#3052).

Each tool round-trips through the real `template` entity routes: a site-scope Template
lands in the Site's `_config/entities/templates.json` with its HTML beside it, a Page saves
without its page details, the HTML is sanitized like page content, rename keeps the HTML,
delete removes both files, and My templates (user scope) lists separately.
"""

from __future__ import annotations

import json

import pytest

from haxcms_mcp.models.item import Item
from tests.harness.haxcms_runtime import HaxcmsRuntime
from tests.harness.mcp_client import McpTestClient

pytestmark = pytest.mark.integration


async def test_templates_round_trip(
    mcp: McpTestClient, site: str, haxcms: HaxcmsRuntime, page: Item
) -> None:
    saved = await mcp.call(
        "save_template",
        title="Callout",
        html="<p>Hello <strong>there</strong></p><script>alert(1)</script>",
        description="A short callout",
        site=site,
    )
    assert saved["scope"] == "site" and saved["template_type"] == "area"
    assert "<script" not in saved["html"] and "<strong>there</strong>" in saved["html"]

    index_path = haxcms.site_dir(site) / "_config" / "entities" / "templates.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    assert [item["id"] for item in index["items"]] == [saved["id"]]
    html_path = haxcms.site_dir(site) / "_config" / "templates" / f"{saved['id']}.html"
    assert html_path.is_file()

    whole = await mcp.call(
        "save_template", title="Whole page", page=page.id, scope="user", site=site
    )
    assert whole["template_type"] == "page" and whole["scope"] == "user"
    assert "page-break" not in whole["html"]

    listed = await mcp.call("list_templates", site=site)
    assert listed["scopes"] == ["site", "user"]
    assert {(t["title"], t["scope"]) for t in listed["templates"]} >= {
        ("Callout", "site"),
        ("Whole page", "user"),
    }
    assert all("html" not in t for t in listed["templates"])

    renamed = await mcp.call(
        "rename_template", template_id=saved["id"], title="Renamed callout", site=site
    )
    assert renamed["title"] == "Renamed callout" and renamed["html"] == saved["html"]
    fetched = await mcp.call("get_template", template_id=saved["id"], site=site)
    assert fetched["description"] == "A short callout"

    await mcp.call("delete_template", template_id=saved["id"], site=site)
    await mcp.call("delete_template", template_id=whole["id"], scope="user", site=site)
    assert not html_path.exists()
    after = await mcp.call("list_templates", site=site)
    assert all(t["id"] not in {saved["id"], whole["id"]} for t in after["templates"])
