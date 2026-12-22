"""Theme settings tools against the live instance (haxtheweb/issues#3467).

The Site is switched to a theme of its own that names a settings form (the GeoCities
pattern: `metadata.theme.settings` pointing into `custom/`), then: the form and defaults
read back, a save lands in `_config/themes/<element>.json` with the values in effect, an
unknown setting is refused with nothing written, a theme without a form reads as an empty form
and refuses a save, and an unknown theme is NOT_FOUND.
"""

from __future__ import annotations

import json

import pytest

from haxcms_mcp.errors import ErrorCode
from tests.harness.haxcms_runtime import HaxcmsRuntime
from tests.harness.mcp_client import McpTestClient

pytestmark = pytest.mark.integration

THEME = "custom-settings-theme"
FORM = {
    "configure": [
        {"property": "tagline", "title": "Tagline", "inputMethod": "textfield"},
        {"property": "showCounter", "title": "Show the counter", "inputMethod": "boolean"},
    ]
}


def use_own_theme(haxcms: HaxcmsRuntime, site: str) -> None:
    site_dir = haxcms.site_dir(site)
    custom = site_dir / "custom"
    custom.mkdir(exist_ok=True)
    (custom / "theme-settings.json").write_text(json.dumps(FORM), encoding="utf-8")
    (custom / "settings.defaults.json").write_text(
        json.dumps({"tagline": "Hello", "showCounter": True}), encoding="utf-8"
    )
    manifest_path = site_dir / "site.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["metadata"]["theme"] = {
        "element": THEME,
        "path": "./custom/build/custom.es6.js",
        "settings": "./custom/theme-settings.json",
        "variables": {},
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")


async def test_theme_settings_round_trip(
    mcp: McpTestClient, site: str, haxcms: HaxcmsRuntime
) -> None:
    use_own_theme(haxcms, site)
    shown = await mcp.call("get_theme_settings", site=site)
    assert shown["theme"] == THEME
    assert [f["property"] for f in shown["fields"]] == ["tagline", "showCounter"]
    assert shown["values"] == {"tagline": "Hello", "showCounter": True}
    assert shown["saved"] is False

    saved = await mcp.call(
        "save_theme_settings", values={"tagline": "From MCP", "showCounter": "false"}, site=site
    )
    assert saved["values"] == {"tagline": "From MCP", "showCounter": False}
    stored = haxcms.site_dir(site) / "_config" / "themes" / f"{THEME}.json"
    assert json.loads(stored.read_text(encoding="utf-8"))["values"] == saved["values"]

    before = stored.read_text(encoding="utf-8")
    refused = await mcp.call_error("save_theme_settings", values={"apiKey": "k"}, site=site)
    assert ErrorCode.INVALID_ARGUMENT.value in refused
    assert stored.read_text(encoding="utf-8") == before

    # a theme with no settings form answers an empty form (site-spec getThemeSettings);
    # only a theme the site doesn't know is NOT_FOUND
    empty = await mcp.call("get_theme_settings", theme="clean-one", site=site)
    assert empty["fields"] == [] and empty["values"] == {}
    assert empty["saved"] is False
    missing = await mcp.call_error("get_theme_settings", theme="no-such-theme", site=site)
    assert ErrorCode.NOT_FOUND.value in missing
    # nothing can be saved for a theme with no settings form
    no_form = await mcp.call_error(
        "save_theme_settings", values={"tagline": "x"}, theme="clean-one", site=site
    )
    assert ErrorCode.NOT_FOUND.value in no_form
