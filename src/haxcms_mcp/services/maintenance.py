"""Site upkeep services (haxtheweb/issues#3553): trash, archived sites, jobs, plugins,
link checks, lineage, revision compares, site-wide replace and block usage.

Each function is a thin, validated wrapper over one HAXcms route (see `client/site_api.py`
and `client/system_api.py`); writes take the per-site lock like every other service write.
"""

from __future__ import annotations

import re
from typing import Any, Final

from lxml import html as lxml_html

from haxcms_mcp.client import HaxcmsClient, site_api, system_api
from haxcms_mcp.errors import ErrorCode, HaxcmsMcpError
from haxcms_mcp.models.item import Item
from haxcms_mcp.models.maintenance import (
    ArchivedSite,
    ArchivedSiteList,
    BlockUsage,
    BlockUsagePage,
    Job,
    JobList,
    Lineage,
    LinkCheck,
    LinkCheckResult,
    Plugin,
    PluginList,
    PluginSettings,
    PluginToggle,
    ReplacedPage,
    RevisionCompare,
    RevisionFieldChange,
    SiteReplace,
    SiteRestore,
    TrashEntry,
    TrashList,
    TrashPurge,
)
from haxcms_mcp.services import pages as pages_service
from haxcms_mcp.services.locks import site_lock

# path segments the HAXcms routes accept (TrashId / job id / plugin id patterns)
_TRASH_ID_RE: Final = re.compile(r"^[A-Za-z0-9_-]{1,200}$")
_JOB_ID_RE: Final = re.compile(r"^job-[0-9a-f]{20}$")
_PLUGIN_ID_RE: Final = re.compile(r"^[a-z0-9][a-z0-9-_]{0,99}$")
_ARCHIVED_NAME_RE: Final = re.compile(r"^[a-z0-9][a-z0-9-_]{0,199}$")
_REVISION_RE: Final = re.compile(r"^[0-9a-f]{7,64}$")
_TAG_RE: Final = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)+$")

MAX_LINKS_PER_CHECK: Final = 25  # LinkCheckRequest maxItems
MAX_REPLACE_TEXT: Final = 256
_LINK_ATTRS: Final = ("href", "src")


def _check(value: str, pattern: re.Pattern[str], what: str, hint: str) -> str:
    cleaned = (value or "").strip()
    if not pattern.match(cleaned):
        raise HaxcmsMcpError(ErrorCode.INVALID_ARGUMENT, f"invalid {what}: {value!r}", hint=hint)
    return cleaned


# --- Trash -----------------------------------------------------------------------------------


async def list_trash(client: HaxcmsClient, site: str) -> TrashList:
    entries = [TrashEntry.from_api(e) for e in await site_api.list_trash(client, site)]
    return TrashList(site=site, count=len(entries), items=entries)


async def restore_trash_item(client: HaxcmsClient, site: str, trash_id: str) -> Item:
    trash_id = _check(trash_id, _TRASH_ID_RE, "trash id", "use an id from list_trash")
    async with site_lock(site):
        return Item.from_api(await site_api.restore_trash_item(client, site, trash_id))


async def purge_trash_item(client: HaxcmsClient, site: str, trash_id: str) -> TrashPurge:
    trash_id = _check(trash_id, _TRASH_ID_RE, "trash id", "use an id from list_trash")
    async with site_lock(site):
        data = await site_api.purge_trash_item(client, site, trash_id)
    return TrashPurge(site=site, purged=1, trash_ids=[str(data.get("id") or trash_id)])


async def empty_trash(client: HaxcmsClient, site: str) -> TrashPurge:
    async with site_lock(site):
        data = await site_api.empty_trash(client, site)
    purged = data.get("purged")
    return TrashPurge(site=site, purged=purged if isinstance(purged, int) else 0)


# --- Archived sites ---------------------------------------------------------------------------


async def list_archived_sites(client: HaxcmsClient) -> ArchivedSiteList:
    data = await system_api.list_archived_sites(client)
    raw = data.get("items")
    sites = [ArchivedSite.from_api(r) for r in raw if isinstance(r, dict)] if raw else []
    return ArchivedSiteList(count=len(sites), sites=sites)


async def restore_archived_site(client: HaxcmsClient, archived_name: str) -> SiteRestore:
    archived_name = _check(
        archived_name,
        _ARCHIVED_NAME_RE,
        "archived site",
        "use archived_name from list_archived_sites",
    )
    data = await system_api.restore_archived_site(client, archived_name)
    return SiteRestore(
        name=str(data.get("name") or ""),
        archived_name=str(data.get("archivedName") or archived_name),
        detail=str(data.get("detail") or "Site restored"),
    )


# --- Jobs --------------------------------------------------------------------------------------


async def list_jobs(client: HaxcmsClient) -> JobList:
    jobs = [Job.from_api(j) for j in await system_api.list_jobs(client)]
    return JobList(count=len(jobs), jobs=jobs)


async def get_job(client: HaxcmsClient, job_id: str) -> Job:
    job_id = _check(job_id, _JOB_ID_RE, "job id", "job ids look like job-<20 hex>; see list_jobs")
    return Job.from_api(await system_api.get_job(client, job_id))


async def cancel_job(client: HaxcmsClient, job_id: str) -> Job:
    job_id = _check(job_id, _JOB_ID_RE, "job id", "job ids look like job-<20 hex>; see list_jobs")
    return Job.from_api(await system_api.cancel_job(client, job_id))


# --- Plugins -------------------------------------------------------------------------------


def _plugin_id(plugin: str) -> str:
    return _check(plugin, _PLUGIN_ID_RE, "plugin id", "use an id from list_plugins")


async def list_plugins(client: HaxcmsClient, site: str, *, include_hidden: bool) -> PluginList:
    records = await site_api.list_plugins(client, site)
    if not include_hidden:
        records = [r for r in records if not r.get("hidden")]
    plugins = [Plugin.from_api(r) for r in records]
    return PluginList(site=site, count=len(plugins), plugins=plugins)


async def set_plugin_enabled(
    client: HaxcmsClient,
    site: str,
    plugin: str,
    *,
    enabled: bool,
    options: dict[str, Any] | None = None,
) -> PluginToggle:
    plugin = _plugin_id(plugin)
    if options:
        bad = [k for k, v in options.items() if not isinstance(v, bool | str)]
        if bad:
            raise HaxcmsMcpError(
                ErrorCode.INVALID_ARGUMENT,
                f"enable options must be true/false or text: {', '.join(sorted(bad))}",
                hint="see the plugin's enable_options in list_plugins",
            )
    async with site_lock(site):
        if enabled:
            data = await site_api.enable_plugin(client, site, plugin, options)
        else:
            data = await site_api.disable_plugin(client, site, plugin)
    chosen = data.get("options")
    return PluginToggle(
        site=site,
        id=str(data.get("id") or plugin),
        status=str(data.get("status") or ""),
        options=chosen if isinstance(chosen, dict) and chosen else None,
    )


def _settings(site: str, plugin: str, data: dict[str, Any]) -> PluginSettings:
    fields = data.get("fields")
    values = data.get("values")
    unmet = data.get("unmet")
    return PluginSettings(
        site=site,
        id=str(data.get("id") or plugin),
        scope=str(data.get("scope") or ""),
        status=str(data.get("status") or ""),
        fields=[f for f in fields if isinstance(f, dict)] if isinstance(fields, list) else [],
        values=values if isinstance(values, dict) else {},
        unmet=unmet if isinstance(unmet, list) else [],
    )


def _secret_fields(settings: dict[str, Any]) -> set[str]:
    """Names of the fields the plugin declares secret, or whose saved value is a secret mask."""
    names: set[str] = set()
    for field in settings.get("fields") or []:
        if isinstance(field, dict) and (field.get("secret") or field.get("type") == "password"):
            name = field.get("name") or field.get("property") or field.get("id")
            if isinstance(name, str):
                names.add(name)
    for key, value in (settings.get("values") or {}).items():
        if isinstance(value, dict) and value.get("secret"):
            names.add(key)
    return names


async def get_plugin_settings(client: HaxcmsClient, site: str, plugin: str) -> PluginSettings:
    plugin = _plugin_id(plugin)
    return _settings(site, plugin, await site_api.get_plugin_settings(client, site, plugin))


async def save_plugin_settings(
    client: HaxcmsClient, site: str, plugin: str, values: dict[str, Any]
) -> PluginSettings:
    """Save NON-secret settings. Secrets (API keys, passwords) never pass through an agent:
    a value for a secret field is refused, and the person enters it in Site Settings."""
    plugin = _plugin_id(plugin)
    if not values:
        raise HaxcmsMcpError(ErrorCode.INVALID_ARGUMENT, "values is empty: nothing to save")
    current = await site_api.get_plugin_settings(client, site, plugin)
    secret = sorted(_secret_fields(current) & set(values))
    if secret:
        raise HaxcmsMcpError(
            ErrorCode.INVALID_ARGUMENT,
            f"secret settings cannot be set through MCP: {', '.join(secret)}",
            hint="ask the person to enter secrets in Site Settings > Plugins themselves",
        )
    async with site_lock(site):
        data = await site_api.save_plugin_settings(client, site, plugin, values)
    return _settings(site, plugin, data)


# --- Site checks ---------------------------------------------------------------------------


def outside_links(html: str) -> list[str]:
    """Distinct http(s) hrefs/srcs in page HTML, in document order (pure)."""
    if not html.strip():
        return []
    try:
        root = lxml_html.fragment_fromstring(html, create_parent="div")
    except (ValueError, TypeError):
        return []
    seen: dict[str, None] = {}
    for element in root.iter():
        for attr in _LINK_ATTRS:
            value = element.get(attr) if hasattr(element, "get") else None
            if isinstance(value, str) and re.match(r"^https?://", value.strip(), re.I):
                seen.setdefault(value.strip(), None)
    return list(seen)


async def check_links(
    client: HaxcmsClient, site: str, *, page: str | None, links: list[str] | None
) -> LinkCheck:
    if (page is None) == (not links):
        raise HaxcmsMcpError(
            ErrorCode.INVALID_ARGUMENT,
            "give exactly one of page or links",
            hint="page checks the outside links on that page; links checks the hrefs given",
        )
    if page is not None:
        item = await pages_service.find_page(client, site, page, include_content=True)
        wanted = outside_links(item.content or "")
    else:
        wanted = list(dict.fromkeys(link.strip() for link in links or [] if link.strip()))
    send, rest = wanted[:MAX_LINKS_PER_CHECK], wanted[MAX_LINKS_PER_CHECK:]
    if not send:
        return LinkCheck(site=site, count=0, checked=0, cached=0, deferred=0, results=[])
    data = await site_api.check_links(client, site, send)
    results = [
        LinkCheckResult(
            href=str(r.get("href") or ""),
            state=str(r.get("state") or ""),
            reason=str(r.get("reason") or ""),
            status=r.get("status") if isinstance(r.get("status"), int) else None,
            final_url=str(r.get("finalUrl") or ""),
            cached=bool(r.get("cached")),
        )
        for r in data.get("results") or []
        if isinstance(r, dict)
    ]

    def count(key: str) -> int:
        value = data.get(key)
        return value if isinstance(value, int) else 0

    return LinkCheck(
        site=site,
        count=len(results),
        checked=count("checked"),
        cached=count("cached"),
        deferred=count("deferred"),
        not_sent=rest,
        results=results,
    )


async def get_lineage(client: HaxcmsClient, site: str) -> Lineage:
    data = await site_api.get_lineage(client, site)
    raw = data.get("entries")
    entries = [e for e in raw if isinstance(e, dict)] if isinstance(raw, list) else []
    return Lineage(site=site, count=len(entries), entries=entries)


async def compare_revisions(
    client: HaxcmsClient, site: str, page: str, from_hash: str, to_hash: str
) -> RevisionCompare:
    hint = "use git hashes from list_page_revisions"
    from_hash = _check(from_hash.lower(), _REVISION_RE, "revision", hint)
    to_hash = _check(to_hash.lower(), _REVISION_RE, "revision", hint)
    item = await pages_service.find_page(client, site, page)
    data = await site_api.compare_revisions(client, site, item.id or page, from_hash, to_hash)

    def side(key: str) -> tuple[str, str]:
        raw = data.get(key)
        raw = raw if isinstance(raw, dict) else {}
        revision = raw.get("revision")
        revision = revision if isinstance(revision, dict) else {}
        return str(revision.get("hash") or ""), str(raw.get("content") or "")

    from_rev, from_content = side("from")
    to_rev, to_content = side("to")
    changes = [
        RevisionFieldChange(
            field=str(c.get("field") or ""),
            from_value=str(c.get("from") or ""),
            to_value=str(c.get("to") or ""),
        )
        for c in data.get("itemMetadataChanges") or []
        if isinstance(c, dict)
    ]
    return RevisionCompare(
        node_id=str(data.get("nodeId") or item.id),
        node_slug=str(data.get("nodeSlug") or item.slug),
        node_title=str(data.get("nodeTitle") or item.title),
        from_hash=from_rev or from_hash,
        to_hash=to_rev or to_hash,
        content_changed=bool(data.get("contentChanged")),
        from_content=from_content,
        to_content=to_content,
        detail_changes=changes,
    )


def _count(content: str, search: str, case_sensitive: bool) -> int:
    if case_sensitive:
        return content.count(search)
    return content.lower().count(search.lower())


async def _all_pages(client: HaxcmsClient, site: str) -> list[Item]:
    pages: list[Item] = []
    offset = 0
    while True:
        batch = await pages_service.list_pages(
            client, site, include_content=True, limit=pages_service.PAGE_LIMIT_MAX, offset=offset
        )
        pages.extend(batch.items)
        offset += len(batch.items)
        if not batch.items or offset >= batch.total:
            return pages


async def replace_text(
    client: HaxcmsClient,
    site: str,
    search: str,
    replace: str,
    *,
    pages: list[str] | None,
    case_sensitive: bool,
    apply: bool,
) -> SiteReplace:
    """Find (and, with `apply`, replace) text across page bodies.

    Locked pages are never rewritten: the page lock guards a person's content. The route
    works on the stored HTML, so markup (`<`, `>`) is refused rather than risk rewriting
    tags; text inside attribute values (link addresses, alt text) does match.
    """
    if not search or not search.strip():
        raise HaxcmsMcpError(ErrorCode.INVALID_ARGUMENT, "search must not be empty")
    if len(search) > MAX_REPLACE_TEXT or len(replace) > MAX_REPLACE_TEXT:
        raise HaxcmsMcpError(
            ErrorCode.INVALID_ARGUMENT,
            f"search and replace are limited to {MAX_REPLACE_TEXT} characters",
        )
    if any(ch in search + replace for ch in "<>"):
        raise HaxcmsMcpError(
            ErrorCode.INVALID_ARGUMENT,
            "search and replace must be plain text, not markup",
            hint="use the block tools (replace_block, set_block_text) to change elements",
        )
    if len(replace.strip()) == 1:
        raise HaxcmsMcpError(
            ErrorCode.INVALID_ARGUMENT,
            "replace must be empty (remove every match) or more than 1 character",
        )
    replace = replace.strip()
    every = await _all_pages(client, site)
    if pages:
        wanted: set[str] = set()
        for ref in pages:
            wanted.add((await pages_service.find_page(client, site, ref)).id)
        every = [p for p in every if p.id in wanted]
    matching: list[tuple[Item, int]] = []
    skipped_locked: list[str] = []
    for page_item in every:
        found = _count(page_item.content or "", search, case_sensitive)
        if not found:
            continue
        if page_item.metadata.locked:
            skipped_locked.append(page_item.id)
        else:
            matching.append((page_item, found))
    preview = SiteReplace(
        site=site,
        applied=False,
        search=search,
        replace=replace,
        pages=[
            ReplacedPage(id=p.id, title=p.title, slug=p.slug, replacements=n) for p, n in matching
        ],
        total_replacements=sum(n for _, n in matching),
        skipped_locked=skipped_locked,
    )
    if not apply or not matching:
        return preview
    async with site_lock(site):
        data = await site_api.replace_content(
            client,
            site,
            search,
            replace,
            node_ids=[p.id for p, _ in matching],
            case_sensitive=case_sensitive,
        )
    changed = [
        ReplacedPage(
            id=str(i.get("id") or ""),
            title=str(i.get("title") or ""),
            slug=str(i.get("slug") or ""),
            replacements=i.get("replacements") if isinstance(i.get("replacements"), int) else 0,
        )
        for i in data.get("items") or []
        if isinstance(i, dict)
    ]
    total = data.get("totalReplacements")
    return preview.model_copy(
        update={
            "applied": True,
            "pages": changed,
            "total_replacements": total if isinstance(total, int) else 0,
        }
    )


async def block_usage(
    client: HaxcmsClient, site: str, tag: str, *, limit: int, offset: int
) -> BlockUsage:
    tag = _check(
        tag.lower(),
        _TAG_RE,
        "block tag",
        "a custom element tag with a dash, e.g. video-player (see list_blocks)",
    )
    data = await site_api.block_usage(
        client,
        site,
        tag,
        limit=max(1, min(int(limit), pages_service.PAGE_LIMIT_MAX)),
        offset=max(0, int(offset)),
    )
    found = [
        BlockUsagePage(id=item.id, title=item.title, slug=item.slug, published=item.published)
        for item in (Item.from_api(r) for r in data.get("items") or [] if isinstance(r, dict))
    ]
    total = data.get("total")
    return BlockUsage(
        site=site,
        block=tag,
        count=len(found),
        total=total if isinstance(total, int) else len(found),
        pages=found,
    )
