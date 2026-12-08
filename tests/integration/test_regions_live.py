"""Region record tools against the live instance (haxtheweb/issues#3408).

A record lands in the Site's `_config/entities/regions.json` with its HTML beside it, a
page-scoped record stores the page id, records stack in one region, replace keeps the id,
and delete removes the HTML file.
"""

from __future__ import annotations

import json

import pytest

from haxcms_mcp.models.item import Item
from tests.harness.haxcms_runtime import HaxcmsRuntime
from tests.harness.mcp_client import McpTestClient

pytestmark = pytest.mark.integration


async def test_regions_round_trip(
    mcp: McpTestClient, site: str, haxcms: HaxcmsRuntime, page: Item
) -> None:
    everywhere = await mcp.call(
        "save_region",
        title="Call us",
        html="<p>Call <strong>555</strong></p><script>alert(1)</script>",
        region="footerPrimary",
        site=site,
    )
    assert everywhere["visibility"] == "everywhere" and everywhere.get("page") is None
    assert "<script" not in everywhere["html"]

    on_page = await mcp.call(
        "save_region",
        title="Page note",
        html="<p>Only here</p>",
        region="footerPrimary",
        visibility="page",
        page=page.slug,
        site=site,
    )
    assert on_page["page"] == page.id

    index_path = haxcms.site_dir(site) / "_config" / "entities" / "regions.json"
    ids = [item["id"] for item in json.loads(index_path.read_text(encoding="utf-8"))["items"]]
    assert everywhere["id"] in ids and on_page["id"] in ids

    listed = await mcp.call("list_regions", region="footerPrimary", site=site)
    assert {r["id"] for r in listed["records"]} >= {everywhere["id"], on_page["id"]}

    replaced = await mcp.call(
        "save_region",
        title="Call us today",
        html="<p>Call 555</p>",
        region="footerPrimary",
        region_id=everywhere["id"],
        site=site,
    )
    assert replaced["id"] == everywhere["id"] and replaced["title"] == "Call us today"
    assert (await mcp.call("get_region", region_id=everywhere["id"], site=site))[
        "html"
    ] == "<p>Call 555</p>"

    html_path = haxcms.site_dir(site) / "_config" / "regions" / f"{on_page['id']}.html"
    assert html_path.is_file()
    await mcp.call("delete_region", region_id=on_page["id"], site=site)
    await mcp.call("delete_region", region_id=everywhere["id"], site=site)
    assert not html_path.exists()
