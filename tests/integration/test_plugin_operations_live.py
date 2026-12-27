"""Live tests for the operations plugins offer to agents (haxtheweb/issues#3524), with a
plugin (`tests/fixtures/plugins/agent-notes`) that has a read, a write and one it keeps to
itself."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from tests.harness.haxcms_runtime import HaxcmsRuntime
from tests.harness.mcp_client import McpTestClient

pytestmark = pytest.mark.integration

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "plugins" / "agent-notes"


@pytest.fixture
def notes_plugin(haxcms: HaxcmsRuntime) -> None:
    """Installed for every site. Before the site is created: NodeJS reads a site's installed
    plugins once and keeps them."""
    assert haxcms.runtime_root is not None
    target = haxcms.runtime_root / "_plugins" / "agent-notes"
    shutil.copytree(FIXTURE, target, dirs_exist_ok=True)


async def test_a_plugin_offers_its_operations_only_while_it_is_on(
    notes_plugin: None, mcp: McpTestClient, site: str
) -> None:
    assert (await mcp.call("list_plugin_operations", plugin="agent-notes", site=site))["count"] == 0
    await mcp.call("enable_plugin", plugin="agent-notes", site=site)

    listed = await mcp.call("list_plugin_operations", plugin="agent-notes", site=site)
    offered = {o["operation"]: o for o in listed["operations"]}
    assert set(offered) == {"notesList", "notesChange"}  # notesDelete is not marked for agents
    assert offered["notesList"]["writes"] is False and offered["notesChange"]["writes"] is True

    call = {"plugin": "agent-notes", "site": site}
    read = await mcp.call(
        "read_plugin_operation", operation="notesList", params={"q": "ice & snow"}, **call
    )
    assert read["result"] == {"q": "ice & snow", "notes": ["one"]}
    change = {"operation": "notesChange", "params": {"id": "a b"}}
    wrote = await mcp.call("run_plugin_operation", body={"text": "new"}, **change, **call)
    assert wrote["result"] == {"id": "a b", "text": "new"}
    # what the plugin says is wrong reaches the agent in the plugin's words
    refused = await mcp.call_error("run_plugin_operation", body={}, **change, **call)
    assert "Write some text" in refused and "{" not in refused
    assert "NOT_FOUND" in await mcp.call_error(
        "run_plugin_operation", operation="notesDelete", params={"id": "a"}, **call
    )

    await mcp.call("disable_plugin", plugin="agent-notes", site=site)
    assert "NOT_FOUND" in await mcp.call_error(
        "read_plugin_operation", operation="notesList", **call
    )
