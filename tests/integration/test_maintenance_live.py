"""Live integration tests for the site upkeep tools (haxtheweb/issues#3553): trash,
archived sites, jobs, plugins, link checks, lineage, revision compares, find and replace,
block usage, and the Markdown import kind. Every call goes through the MCP client, so each
structured result is also checked against the tool's declared outputSchema."""

from __future__ import annotations

import base64
import secrets

import pytest

from haxcms_mcp.client import HaxcmsClient
from haxcms_mcp.models.item import Item
from haxcms_mcp.services import pages as pages_service
from haxcms_mcp.services import sites as sites_service
from tests.harness.mcp_client import McpTestClient

pytestmark = pytest.mark.integration


async def test_delete_goes_to_trash_and_restores(
    mcp: McpTestClient, client: HaxcmsClient, site: str
) -> None:
    parent = await pages_service.create_page(client, site, "Unit One")
    child = await pages_service.create_page(client, site, "Lesson A", parent=parent.id)

    deleted = await mcp.call("delete_page", page=parent.id, site=site)
    assert deleted["id"] == parent.id
    trash_id = deleted["trash_id"]
    # the child moved up one level into the deleted parent's place
    assert (await pages_service.find_page(client, site, child.id)).parent is None

    trash = await mcp.call("list_trash", site=site)
    assert trash["count"] == 1
    entry = trash["items"][0]
    assert entry["id"] == trash_id and entry["item_id"] == parent.id
    assert entry["via"] == "deleteNode"

    restored = await mcp.call("restore_deleted_page", trash_id=trash_id, site=site)
    assert restored["id"] == parent.id
    assert (await mcp.call("list_trash", site=site))["count"] == 0


async def test_purge_and_empty_trash(mcp: McpTestClient, client: HaxcmsClient, site: str) -> None:
    first = await pages_service.create_page(client, site, "Gone One")
    second = await pages_service.create_page(client, site, "Gone Two")
    one = await mcp.call("delete_page", page=first.id, site=site)
    await mcp.call("delete_page", page=second.id, site=site)

    purged = await mcp.call("purge_deleted_page", trash_id=one["trash_id"], site=site)
    assert purged["purged"] == 1
    assert (await mcp.call("list_trash", site=site))["count"] == 1

    emptied = await mcp.call("empty_trash", site=site)
    assert emptied["purged"] == 1
    assert (await mcp.call("list_trash", site=site))["count"] == 0


async def test_archive_then_restore_site(mcp: McpTestClient, client: HaxcmsClient) -> None:
    name = f"mcp-t-{secrets.token_hex(4)}"
    await sites_service.create_site(client, name)
    try:
        archived = await mcp.call("archive_site", site=name)
        listing = await mcp.call("list_archived_sites")
        match = [s for s in listing["sites"] if s["archived_name"] == archived["archived_name"]]
        assert match and match[0]["name"] == name

        restored = await mcp.call("restore_archived_site", archived_name=archived["archived_name"])
        assert restored["name"] == name
        assert name in {s.name for s in await sites_service.list_sites(client)}
    finally:
        await sites_service.archive_site(client, name)


async def test_jobs_list_and_bad_ids(mcp: McpTestClient) -> None:
    jobs = await mcp.call("list_jobs")
    assert jobs["count"] == len(jobs["jobs"])
    assert "INVALID_ARGUMENT" in await mcp.call_error("get_job", job_id="../etc")
    assert "NOT_FOUND" in await mcp.call_error("get_job", job_id="job-" + "0" * 20)


async def test_plugins_list_enable_disable(mcp: McpTestClient, site: str) -> None:
    listing = await mcp.call("list_plugins", site=site)
    assert listing["count"] == len(listing["plugins"]) > 0
    # a plugin with no settings, options or dependencies that the deployment leaves alone
    simple = next(
        p
        for p in listing["plugins"]
        if p["status"] == "available"
        and not (p["locked"] or p["blocked"] or p["enable_options"] or p["dependencies"])
    )
    enabled = await mcp.call("enable_plugin", plugin=simple["id"], site=site)
    assert enabled["id"] == simple["id"] and enabled["status"] in ("active", "inactive")
    after = {p["id"]: p for p in (await mcp.call("list_plugins", site=site))["plugins"]}
    assert after[simple["id"]]["enabled"] is True

    disabled = await mcp.call("disable_plugin", plugin=simple["id"], site=site)
    assert disabled["status"] == "available"


async def test_plugin_settings_never_take_secrets(mcp: McpTestClient, site: str) -> None:
    listing = await mcp.call("list_plugins", include_hidden=True, site=site)
    with_form = [p for p in listing["plugins"] if p["settings_form"]]
    if not with_form:
        pytest.skip("no installed plugin declares a settings form")
    settings = await mcp.call("get_plugin_settings", plugin=with_form[0]["id"], site=site)
    assert settings["id"] == with_form[0]["id"]
    for value in settings["values"].values():
        if isinstance(value, dict) and value.get("secret"):
            assert set(value) <= {"secret", "set"}  # the value itself never comes back
    secret = next(
        (k for k, v in settings["values"].items() if isinstance(v, dict) and v.get("secret")),
        None,
    )
    if secret is not None:
        error = await mcp.call_error(
            "save_plugin_settings",
            plugin=with_form[0]["id"],
            values={secret: "sk-should-never-pass"},
            site=site,
        )
        assert "secret settings cannot be set through MCP" in error


async def _seed(client: HaxcmsClient, site: str, item: Item, html: str) -> None:
    from haxcms_mcp.services.content import service as content_service

    await content_service.set_page_content(client, site, item.id, html)


async def test_replace_text_previews_then_applies_and_skips_locked(
    mcp: McpTestClient, client: HaxcmsClient, site: str
) -> None:
    open_page = await pages_service.create_page(client, site, "Open Page")
    locked_page = await pages_service.create_page(client, site, "Locked Page")
    await _seed(client, site, open_page, "<p>The old name, and the old name again.</p>")
    await _seed(client, site, locked_page, "<p>The old name stays here.</p>")
    await pages_service.update_page_details(client, site, locked_page.id, locked=True)

    preview = await mcp.call(
        "replace_text_in_site", search="old name", replace="new name", site=site
    )
    assert preview["applied"] is False
    assert [p["id"] for p in preview["pages"]] == [open_page.id]
    assert preview["total_replacements"] == 2
    assert preview["skipped_locked"] == [locked_page.id]
    body = (await pages_service.find_page(client, site, open_page.id, include_content=True)).content
    assert "old name" in (body or "")  # a preview changes nothing

    applied = await mcp.call(
        "replace_text_in_site", search="old name", replace="new name", apply=True, site=site
    )
    assert applied["applied"] is True and applied["total_replacements"] == 2
    body = (await pages_service.find_page(client, site, open_page.id, include_content=True)).content
    assert "new name" in (body or "") and "old name" not in (body or "")
    locked_body = (
        await pages_service.find_page(client, site, locked_page.id, include_content=True)
    ).content
    assert "old name" in (locked_body or "")

    assert "markup" in await mcp.call_error(
        "replace_text_in_site", search="<p>", replace="x x", apply=True, site=site
    )


async def test_compare_revisions_and_block_usage(
    mcp: McpTestClient, client: HaxcmsClient, site: str, page: Item
) -> None:
    await _seed(client, site, page, "<p>First words.</p>")
    await _seed(
        client,
        site,
        page,
        '<p>Second words.</p><video-player source="https://www.youtube.com/watch?v=dQw4w9WgXcQ"></video-player>',
    )
    revisions = (await pages_service.list_page_revisions(client, site, page.id))["revisions"]
    newest, older = revisions[0].hash, revisions[1].hash
    compared = await mcp.call(
        "compare_page_revisions", page=page.id, from_revision=older, to_revision=newest, site=site
    )
    assert compared["node_id"] == page.id
    assert compared["content_changed"] is True
    assert "Second words." in compared["to_content"]

    usage = await mcp.call("find_block_usage", tag="video-player", site=site)
    assert usage["block"] == "video-player"
    assert page.id in [p["id"] for p in usage["pages"]]


async def test_check_links_from_a_page_and_lineage(
    mcp: McpTestClient, client: HaxcmsClient, site: str, page: Item
) -> None:
    await _seed(client, site, page, '<p><a href="https://example.invalid/x">x</a></p>')
    checked = await mcp.call("check_links", page=page.id, site=site)
    assert [r["href"] for r in checked["results"]] == ["https://example.invalid/x"]
    assert checked["results"][0]["state"] in ("broken", "check", "skipped")
    outside = await mcp.call("check_links", links=["https://not-in-site.invalid/"], site=site)
    assert outside["results"][0]["state"] == "skipped"

    lineage = await mcp.call("get_site_lineage", site=site)
    assert lineage == {"site": site, "count": 0, "entries": []}


async def test_import_markdown_document(mcp: McpTestClient, site: str) -> None:
    markdown = "# Week One\n\nIntro text.\n\n# Week Two\n\nMore text.\n"
    source = "base64:weeks.md:" + base64.b64encode(markdown.encode()).decode()
    result = await mcp.call("import_document", source=source, method="branch", site=site)
    titles = [p["title"] for p in result["created"]]
    assert "Week One" in titles and "Week Two" in titles
