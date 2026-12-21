"""Theme settings tools (haxtheweb/issues#3467).

The settings a theme offers (a tagline, which flair to show), the same form editors see under
Appearance below the theme picker. Values are kept per theme in the Site's public
`_config/themes/<element>.json`, never in site.json.
"""

from __future__ import annotations

from typing import Any

from fastmcp import FastMCP

from haxcms_mcp.client import HaxcmsClient
from haxcms_mcp.config import Settings
from haxcms_mcp.models.common import dump_model
from haxcms_mcp.models.theme_settings import ThemeSettings
from haxcms_mcp.services import theme_settings as theme_settings_service
from haxcms_mcp.tools._common import output_schema_for, resolve_site, tool_annotations


def register_theme_settings_tools(mcp: FastMCP, settings: Settings, client: HaxcmsClient) -> None:
    """Register the two theme settings tools on the FastMCP app."""

    @mcp.tool(
        annotations=tool_annotations("Get theme settings", read_only=True),
        output_schema=output_schema_for(ThemeSettings),
    )
    async def get_theme_settings(
        theme: str | None = None, site: str | None = None
    ) -> dict[str, Any]:
        """Read a theme's settings form and the values in effect for this Site.

        `theme` is a theme element name; left out, the Site's active theme. `fields` is the
        form (`property`, `title`, `description`, `input_method`: textfield, textarea, url,
        email, colorpicker, number, boolean or select, with `options` for select). `values`
        are the theme's defaults with what the Site saved over them; `saved` says whether it
        saved any. A theme with no settings form answers an empty form (no `fields`, no
        `values`, `saved` false); a theme the Site doesn't know is NOT_FOUND.
        """
        name = resolve_site(site, settings.default_site)
        return dump_model(await theme_settings_service.get_theme_settings(client, name, theme))

    @mcp.tool(
        annotations=tool_annotations("Save theme settings", destructive=True, idempotent=True),
        output_schema=output_schema_for(ThemeSettings),
    )
    async def save_theme_settings(
        values: dict[str, Any], theme: str | None = None, site: str | None = None
    ) -> dict[str, Any]:
        """Save values for a theme's settings; returns the values now in effect.

        `values` holds only the settings to change, by `property` from get_theme_settings;
        null or "" puts a setting back to its default. HAXcms checks each value against the
        theme's form: a setting the form doesn't have, or a value it refuses (text too long,
        not one of a select's options), is INVALID_ARGUMENT and nothing is written. Booleans
        also take "true"/"false", numbers take numeric strings. A theme with no settings form
        has nothing to save: NOT_FOUND.
        """
        name = resolve_site(site, settings.default_site)
        return dump_model(
            await theme_settings_service.save_theme_settings(client, name, values, theme)
        )
