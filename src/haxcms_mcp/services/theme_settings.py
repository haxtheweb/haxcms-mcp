"""Theme settings (haxtheweb/issues#3467).

Read a theme's settings form with this Site's values, and save values, through
/x/api/v1/themes/{themeName}/settings: the route the HAX editor's Appearance uses. HAXcms
checks every value against the theme's own form, so a setting the form doesn't have or a
value it refuses comes back as INVALID_ARGUMENT and nothing is written.
"""

from __future__ import annotations

import re
from typing import Any

from haxcms_mcp.client import HaxcmsClient, site_api
from haxcms_mcp.errors import ErrorCode, HaxcmsMcpError
from haxcms_mcp.models.theme_settings import ThemeSettings, theme_settings_from_data

# a theme element name (a custom element tag)
ELEMENT = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)+$")


async def theme_element(client: HaxcmsClient, site: str, theme: str | None) -> str:
    """`theme` when given, else the Site's theme as site.json names it."""
    if theme is not None and theme.strip() != "":
        name = theme.strip()
        if not ELEMENT.match(name):
            raise HaxcmsMcpError(
                ErrorCode.INVALID_ARGUMENT,
                f"{name!r} is not a theme element name",
                hint="use the theme's tag, for example 'clean-one'",
            )
        return name
    # from site.json: a Site's own theme (in its custom/ folder) is not in the theme
    # registry, so themes/active does not know it
    manifest = await site_api.fetch_site_manifest(client, site)
    metadata = manifest.get("metadata") if isinstance(manifest, dict) else None
    theme_meta = metadata.get("theme") if isinstance(metadata, dict) else None
    element = theme_meta.get("element") if isinstance(theme_meta, dict) else None
    if not isinstance(element, str) or not element:
        raise HaxcmsMcpError(
            ErrorCode.NOT_FOUND, "this Site has no active theme", hint="pass theme="
        )
    return element


async def get_theme_settings(
    client: HaxcmsClient, site: str, theme: str | None = None
) -> ThemeSettings:
    """The theme's settings form and the values in effect."""
    element = await theme_element(client, site, theme)
    return theme_settings_from_data(await site_api.get_theme_settings(client, site, element))


async def save_theme_settings(
    client: HaxcmsClient, site: str, values: dict[str, Any], theme: str | None = None
) -> ThemeSettings:
    """Save values over the values in effect; None or "" puts a setting back to its default."""
    if not isinstance(values, dict) or not values:
        raise HaxcmsMcpError(
            ErrorCode.INVALID_ARGUMENT,
            "values is an object of the settings to change",
            hint="read the form with get_theme_settings first",
        )
    element = await theme_element(client, site, theme)
    return theme_settings_from_data(
        await site_api.save_theme_settings(client, site, element, values)
    )
