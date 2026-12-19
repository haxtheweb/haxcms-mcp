"""Argument completion (`completion/complete`) for the resource templates.

`haxcms://sites/{site}...` completes `{site}` from list_sites, `{id_or_slug}` from the
site's page slugs, and `haxcms://catalog/blocks/{tag}` from the Block Catalog. Completion is
best effort: any failure (no session yet, unknown site) answers with no candidates rather
than an error, so a client typing ahead never sees one.
"""

from __future__ import annotations

import contextlib

import mcp_types
from fastmcp import FastMCP

from haxcms_mcp.client import HaxcmsClient
from haxcms_mcp.config import Settings
from haxcms_mcp.errors import HaxcmsMcpError
from haxcms_mcp.services import outline as outline_service
from haxcms_mcp.services import sites as sites_service
from haxcms_mcp.services.catalog.service import CatalogService
from haxcms_mcp.services.sites import validate_site_name

MAX_CANDIDATES = 100  # the MCP completion contract's cap


def _matching(values: list[str], typed: str) -> list[str]:
    prefix = typed.lower()
    return sorted({v for v in values if v.lower().startswith(prefix)})[:MAX_CANDIDATES]


def register_completions(
    mcp: FastMCP, settings: Settings, client: HaxcmsClient, catalog: CatalogService
) -> None:
    """Register the server's single completion handler."""

    async def sites() -> list[str]:
        return [entry.name for entry in await sites_service.list_sites(client) if entry.name]

    async def slugs(site: str) -> list[str]:
        items = outline_service.flatten(
            await outline_service.get_outline(client, validate_site_name(site.lower()))
        )
        return [item.slug for item in items if item.slug]

    async def tags() -> list[str]:
        return [str(entry["tag"]) for entry in await catalog.list_blocks() if entry.get("tag")]

    @mcp.completion
    async def complete(
        ref: mcp_types.PromptReference | mcp_types.ResourceTemplateReference,
        argument: mcp_types.CompletionArgument,
        context: mcp_types.CompletionContext | None,
    ) -> list[str] | None:
        if not isinstance(ref, mcp_types.ResourceTemplateReference):
            return None
        uri = ref.uri
        typed = argument.value or ""
        with contextlib.suppress(HaxcmsMcpError):
            if uri.startswith("haxcms://catalog/blocks/") and argument.name == "tag":
                return _matching(await tags(), typed)
            if not uri.startswith("haxcms://sites/"):
                return None
            if argument.name == "site":
                return _matching(await sites(), typed)
            if argument.name == "id_or_slug":
                known = (context.arguments or {}) if context else {}
                site = known.get("site") or settings.default_site
                return _matching(await slugs(site), typed) if site else []
        return []
