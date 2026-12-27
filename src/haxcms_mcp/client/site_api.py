"""Typed Site API endpoint helpers (PLAN Phase 2 T2.2, Phase 3 T3.2).

Method, path and the spec-required auth of every call come from the routes generated from
the spec (`generated/site_routes.py`, ADR-0005); `auth=` appears at a call site only where
we deliberately send MORE than the spec requires. This module owns bodies and responses.

Auth per `specs/site-spec.yaml` `security:` blocks (source of truth — API-REF §2.6 was wrong
once already):

* PUBLIC reads (`security: []` global, line 47): `GET site`, `GET themes`, `GET themes/active`,
  `GET items`, `GET items/{idOrSlug}`, `GET search`, `GET tags` — confirmed anonymous 200s in
  the Phase 2 probe. The item/search/tags reads are sent with `auth="bearer"` anyway: the
  routes upgrade visibility for authenticated callers (unpublished items; verified in
  siteRouteUtils.filterItemsForAnonymousAccess).
* bearer + SITE token: `POST items`, `PATCH items/{idOrSlug}`, `DELETE items/{idOrSlug}`,
  `PATCH site/outline`, `POST site/normalize-slugs`, all three revision routes, and all
  five Phase 5 files routes (`GET/POST files`, `GET/PATCH/DELETE files/{uuid}`).

Live facts these helpers encode (Phase 3 source reads, recorded in PROGRESS.md):

* `GET items` paginates: default `page.limit` 25, max 200 — callers must paginate.
* `{idOrSlug}` routes are single-segment Express params and the server `decodeURIComponent`s
  them, so nested slugs (which contain `/`) travel percent-encoded (`quote(..., safe="")`).
* `PATCH items/{idOrSlug}` takes `{site:{name}, operation, ...fields}`, ONE operation per
  request; the response `data` is the updated item (summary shape).
* `POST items` single form: `{site:{name}, node:{id,title,location,duplicate,contents},
  parent, order, indent, description, metadata}`; bulk form: `{site:{name}, items:[...]}`
  (response `data` is the LAST created item — createNode.js).
* revisions `{revisionId}` must be a 7-64 hex git hash; restore needs no body.
* `POST site/normalize-slugs` accepts `preview: true` in the body (no writes, returns the
  planned changes); response `data = {changed, preview, changes, skipped}`.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

from haxcms_mcp.client import HaxcmsClient
from haxcms_mcp.client.envelope import (
    error_from_response,
    unwrap_dict,
    unwrap_full,
    unwrap_list,
)
from haxcms_mcp.errors import ErrorCode, HaxcmsMcpError
from haxcms_mcp.generated import site_routes as routes
from haxcms_mcp.generated.route import q

# --- Phase 2: public site-level reads -------------------------------------------------


async def site_summary(client: HaxcmsClient, site: str) -> dict[str, Any]:
    """GET site -> public SiteSummary `{id, name, title, ..., counts, links}`."""
    response = await client.call(routes.get_site_summary(site))
    return unwrap_dict(response)


async def list_site_themes(client: HaxcmsClient, site: str) -> dict[str, Any]:
    """GET themes -> ThemeCollection `{count, total, page, themes: [...]}` (public)."""
    response = await client.call(routes.list_themes(site))
    return unwrap_dict(response)


async def active_theme(client: HaxcmsClient, site: str) -> dict[str, Any]:
    """GET themes/active -> the site's active theme record (public)."""
    response = await client.call(routes.get_active_theme(site))
    return unwrap_dict(response)


# --- Phase 3: items / outline ----------------------------------------------------------


async def list_items(
    client: HaxcmsClient, site: str, *, params: dict[str, Any] | None = None
) -> dict[str, Any]:
    """GET items -> ItemCollection `{count, total, page, items}`.

    `params` carries the raw query keys (`filter.parent`, `page.limit`, `include`, ...).
    Bearer-authenticated: unpublished items are included.
    """
    response = await client.call(routes.list_items(site), params=params, auth="bearer")
    return unwrap_dict(response)


async def get_item(
    client: HaxcmsClient, site: str, id_or_slug: str, *, include_content: bool = False
) -> dict[str, Any]:
    """GET items/{idOrSlug} -> one item record (404 -> NOT_FOUND; bearer sees unpublished)."""
    params = {"include": "content"} if include_content else None
    response = await client.call(
        routes.get_item_by_id_or_slug(site, id_or_slug), params=params, auth="bearer"
    )
    return unwrap_dict(response)


async def create_item(client: HaxcmsClient, site: str, payload: dict[str, Any]) -> dict[str, Any]:
    """POST items (single `node` form or bulk `items` form) -> the created item (bulk: the
    LAST created item — read createNode.js; callers that need every id supply their own)."""
    response = await client.call(routes.create_item(site), json=payload, site=site)
    return unwrap_dict(response)


async def update_item(
    client: HaxcmsClient, site: str, id_or_slug: str, operation: str, **fields: Any
) -> dict[str, Any]:
    """PATCH items/{idOrSlug} with ONE nodeDetailOperation -> the updated item record."""
    body: dict[str, Any] = {"site": {"name": site}, "operation": operation, **fields}
    response = await client.call(routes.update_item(site, id_or_slug), json=body, site=site)
    return unwrap_dict(response)


async def delete_item(client: HaxcmsClient, site: str, id_or_slug: str) -> dict[str, Any]:
    """DELETE items/{idOrSlug} -> the deleted item record plus `trashId`.

    The page moves to the site's trash (kept 30 days, outside the served site) and its
    children move up one level into its place. `trashId` rides at the top level of the
    envelope, next to `data`; it is copied into the returned record.
    """
    response = await client.call(
        routes.delete_item(site, id_or_slug), json={"site": {"name": site}}, site=site
    )
    body = unwrap_full(response)
    data = body.get("data")
    record: dict[str, Any] = dict(data) if isinstance(data, dict) else {}
    if isinstance(body.get("trashId"), str):
        record["trashId"] = body["trashId"]
    return record


async def save_outline(
    client: HaxcmsClient, site: str, items: list[dict[str, Any]]
) -> dict[str, Any]:
    """PATCH site/outline -> `{items: [...]}` (the FULL manifest after the save).

    Items omitted from `items` are NOT deleted (saveOutline.js: only an explicit
    `delete: true` entry removes a page) but they also keep their old order — send the
    complete list. Unknown ids are created with server-assigned ids.
    """
    response = await client.call(
        routes.update_site_outline(site),
        json={"site": {"name": site}, "items": items},
        site=site,
    )
    return unwrap_dict(response)


async def normalize_slugs(
    client: HaxcmsClient, site: str, *, preview: bool = False
) -> dict[str, Any]:
    """POST site/normalize-slugs -> `{changed, preview, changes, skipped}`.

    Regenerates every slug from its title per Pathauto; items with
    `metadata.overridePathauto` land in `skipped`. `preview=True` plans without writing.
    """
    response = await client.call(
        routes.normalize_site_slugs(site),
        json={"site": {"name": site}, "preview": preview},
        site=site,
    )
    return unwrap_dict(response)


# --- Phase 3: revisions -----------------------------------------------------------------


async def list_revisions(
    client: HaxcmsClient, site: str, id_or_slug: str, *, limit: int = 25, offset: int = 0
) -> dict[str, Any]:
    """GET items/{idOrSlug}/revisions -> `{nodeId, ..., count, total, revisions: [...]}`."""
    response = await client.call(
        routes.list_item_revisions(site, id_or_slug),
        params={"page.limit": limit, "page.offset": offset},
        site=site,
    )
    return unwrap_dict(response)


async def get_revision(
    client: HaxcmsClient, site: str, id_or_slug: str, revision_id: str
) -> dict[str, Any]:
    """GET items/{idOrSlug}/revisions/{hash} -> `{nodeId, ..., revision, content}`."""
    response = await client.call(
        routes.get_item_revision_by_id(site, id_or_slug, revision_id), site=site
    )
    return unwrap_dict(response)


async def restore_revision(
    client: HaxcmsClient, site: str, id_or_slug: str, revision_id: str
) -> dict[str, Any]:
    """POST items/{idOrSlug}/revisions/{hash}/restore -> `{nodeId, restoredFromHash, ...}`."""
    response = await client.call(
        routes.restore_item_revision(site, id_or_slug, revision_id),
        json={"site": {"name": site}},
        site=site,
    )
    return unwrap_dict(response)


# --- Phase 3: search and tags --------------------------------------------------------------


async def search(
    client: HaxcmsClient, site: str, q: str, *, params: dict[str, Any] | None = None
) -> dict[str, Any]:
    """GET search?q=... -> `{count, total, page, results: [...]}` (400 when q is empty)."""
    query: dict[str, Any] = {"q": q, **(params or {})}
    response = await client.call(routes.search_content(site), params=query, auth="bearer")
    return unwrap_dict(response)


async def list_tags(client: HaxcmsClient, site: str) -> dict[str, Any]:
    """GET tags -> `{count, total, page, tags: [{tag, count}]}` sorted by -count."""
    response = await client.call(routes.list_tags(site), auth="bearer")
    return unwrap_dict(response)


# --- Phase 4: content ---------------------------------------------------------------------


async def get_content(
    client: HaxcmsClient, site: str, id_or_slug: str, *, fmt: str = "json"
) -> dict[str, Any]:
    """GET content/{idOrSlug}?format=json -> `{id, slug, title, format, mode, body, links}`.

    Always read with `fmt="json"`: for a single page the route wraps non-JSON-format
    responses in a `<pre>` envelope (live-verified Phase 3). Bearer so unpublished pages
    are readable. `body` never contains the `<page-break>` (stripped on save).
    """
    response = await client.call(
        routes.get_content_by_id_or_slug(site, id_or_slug), params={"format": fmt}, auth="bearer"
    )
    return unwrap_dict(response)


async def patch_content(
    client: HaxcmsClient,
    site: str,
    id_or_slug: str,
    body: str,
    *,
    schema: list[dict[str, Any]] | None = None,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """PATCH content/{idOrSlug} -> the updated item record (updateContent → saveNode).

    `body` MUST start with the `<page-break>` envelope — HAXcms main rejects a body without it
    with a 400 (mapped to INVALID_ARGUMENT); older builds parsed zero segments and silently
    wrote nothing while still answering 200. `schema` fills metadata.images/videos;
    `details` merges node details (configure/advanced shapes).
    """
    payload: dict[str, Any] = {"site": {"name": site}, "body": body}
    if schema is not None:
        payload["schema"] = schema
    if details is not None:
        payload["details"] = details
    response = await client.call(
        routes.update_content_by_id_or_slug(site, id_or_slug), json=payload, site=site
    )
    return unwrap_dict(response)


# --- Phase 4: read-only catalogs (API-REF §8) -------------------------------------------------
#
# Bearer-authenticated (optional upstream, consistent with the other reads); the catalog
# service treats every failure here as "live data unavailable" and stays bundled-only.


async def list_blocks(client: HaxcmsClient, site: str) -> dict[str, Any]:
    """GET blocks -> block records + usage counts."""
    response = await client.call(routes.list_blocks(site), auth="bearer")
    return unwrap_dict(response)


async def get_block(
    client: HaxcmsClient, site: str, tag: str, *, include: str | None = None
) -> dict[str, Any]:
    """GET blocks/{tag}[?include=haxProperties,haxSchema,haxElementSchema] -> one record."""
    params = {"include": include} if include else None
    response = await client.call(routes.get_block_by_name(site, tag), params=params, auth="bearer")
    return unwrap_dict(response)


async def list_schemas(
    client: HaxcmsClient, site: str, *, params: dict[str, Any] | None = None
) -> dict[str, Any]:
    """GET schemas?filter.kind=haxProperties&filter.webcomponentName={tag} -> records.

    Served when the instance can find `<pkg>/lib/<tag>.haxProperties.json` in its build.
    """
    response = await client.call(routes.list_schemas(site), params=params, auth="bearer")
    return unwrap_dict(response)


async def get_custom_element(client: HaxcmsClient, site: str, tag: str) -> dict[str, Any]:
    """GET custom-elements/{tag} -> the wc-registry entry (404 when the tag is unknown)."""
    response = await client.call(routes.get_custom_element_by_name(site, tag), auth="bearer")
    return unwrap_dict(response)


# --- Phase 5: files (API-REF §6) ----------------------------------------------------------
#
# All five routes are bearer + SITE token per specs/site-spec.yaml (listFiles, createFile,
# getFileByUuid, updateFileByUuid, deleteFileByUuid — each `security: [bearerAuth,
# siteTokenHeader]`). Mutations are limited upstream to 500 per 5 minutes per user:site,
# then 429 with Retry-After (the envelope mapper already surfaces RATE_LIMITED with the
# retry-after appended).


async def list_files(
    client: HaxcmsClient, site: str, *, params: dict[str, Any] | None = None
) -> dict[str, Any]:
    """GET files -> FileCollection `{count, total, page, files, orphans}`.

    `params` carries the raw query keys (`filter.type`, `filter.extension`,
    `filter.startsWith`, `filter.nameContains`, `filename`, `page.limit`, `page.offset`,
    `sort`, `fields`). The route auto-indexes on-disk files missing from files.json
    before returning, and flags records whose disk file is gone in `orphans`.
    """
    response = await client.call(routes.list_files(site), params=params, site=site)
    return unwrap_dict(response)


async def upload_file(
    client: HaxcmsClient,
    site: str,
    *,
    filename: str,
    content: bytes,
    mimetype: str,
    node_id: str | None = None,
) -> dict[str, Any]:
    """POST files (multipart) -> `{file: {path, fullUrl, url, type, name, size, uuid, ...}}`.

    The multipart field is `file-upload` (the server also accepts `upload`, `file` or
    `files[]` via multer `.any()`, in that preferred order); `nodeId` optionally associates
    the upload with a page. Upload limit defaults to 50mb (`HAXCMS_UPLOAD_LIMIT`); a
    disallowed extension is refused with HTTP 400 'File type not allowed' (-> INVALID_ARGUMENT).
    """
    files = {"file-upload": (filename, content, mimetype)}
    data = {"nodeId": node_id} if node_id else None
    response = await client.call(routes.create_file(site), data=data, files=files, site=site)
    return unwrap_dict(response)


async def get_file(client: HaxcmsClient, site: str, uuid: str) -> dict[str, Any]:
    """GET files/{uuid} -> one FileRecord (404 -> NOT_FOUND)."""
    response = await client.call(routes.get_file_by_uuid(site, uuid), site=site)
    return unwrap_dict(response)


async def update_file(
    client: HaxcmsClient, site: str, uuid: str, operation: str, **args: Any
) -> dict[str, Any]:
    """PATCH files/{uuid} `{operation, newName?, size?, level?}` -> the operation result.

    Operations: rename, convert-jpg, scale, sepia, black-and-white, rotate-90, compress
    (`level`: light|medium|heavy|maximum), duplicate. Delete uses its own route.
    """
    body: dict[str, Any] = {"operation": operation, **args}
    response = await client.call(routes.update_file_by_uuid(site, uuid), json=body, site=site)
    return unwrap_dict(response)


async def delete_file(client: HaxcmsClient, site: str, uuid: str) -> dict[str, Any]:
    """DELETE files/{uuid} -> the deletion result (no request body)."""
    response = await client.call(routes.delete_file_by_uuid(site, uuid), site=site)
    return unwrap_dict(response)


# --- Phase 6: site settings -----------------------------------------------------------------
#
# All settings routes are bearer + SITE token ('authenticated-site' — the OpenAPI security
# block `[bearerAuth, siteTokenHeader]` read by validateSiteApiRouteAccess) and resolve the
# site from the URL path; site.js `delegateToLegacySiteWrite` requires the site-token header
# and auto-fills body.site.name. Live contract source-verified against ../haxcms-nodejs
# (e969655c), recorded in PROGRESS.md:
#
# * PATCH site (saveManifest): only the SCOPED-DETAILS path is reachable — the full form path
#   needs a haxcms_form_token that only HAXCMS.loadForm mints and NO route exposes loadForm.
#   Scoped detection requires body.manifest to be an OBJECT plus at least one of
#   manifest.site['manifest-title'], manifest.site['manifest-metadata-site-homePageId'],
#   manifest.seo['manifest-metadata-site-settings-sw'|'-forceUpgrade'] (flat body.title/
#   homePageId/sw/forceUpgrade alternates also count) and no haxcms_form_id/token keys.
#   Writes ONLY title (HTML-tag-stripped), homePageId (must match a manifest.items[].id
#   EXACTLY or the key is silently DELETED), settings.sw, settings.forceUpgrade + a version
#   stamp. Response data = the FULL manifest. Gate: siteManifest -> 403.
# * PATCH site/appearance: strict allow-lists — top {site, manifest}, site {name}, manifest
#   {theme}, theme = the 14 manifest-metadata-theme-* keys; ANY extra key -> 400 'Invalid
#   request'. cssVariable is normalized to --simple-colors-default-theme-<color>-7; a new
#   element REPLACES the whole metadata.theme with the registry theme. Response data =
#   {saved: true, appearance: {theme: true}} (NOT the manifest). Gate: themeManifest -> 403.
# * PATCH site/seo: short wrapper keys author.{license,image,name,email,phone,location,
#   website,website2,socialLink,socialLink2} / seo.{description,domain,logo,lang,gaID,
#   private,canonical,pathauto,publishPagesOn}; only PRESENT keys are written; response
#   data = the FULL manifest. Gate: seoManifest -> 403.
# * PATCH site/editor: platform.audience 'novice'|'expert' (400 otherwise); response data =
#   the FULL manifest. Gate: siteManifest -> 403 'Editor settings are disabled...'.
# * PATCH site/blocks: platform.allowedBlocks null (unrestricted) | array; each tag must
#   match /^[a-z][a-z0-9]*$/ or exist in the WC registry, else a GENERIC 400 'Invalid
#   request'; stored deduped + sorted; response data = the FULL manifest. Gate: siteManifest.
# * PATCH site/platform: platform.features — keys from the 21 validFeatureKeys or the legacy
#   aliases, values STRICT JSON booleans; REPLACE semantics (features = {} then only the
#   payload keys are stored), so callers MUST send the full merged set. Response data = the
#   FULL manifest. Gate: siteManifest -> 403 'Platform settings are disabled...'.
# * POST site/updateAlternativeFormats: {format?} in rss|sitemap|search|llms|service-worker
#   (absent/null -> all); response data = {updated: true, site: {name}, format}.
# * GET /_sites/{site}/site.json: PUBLIC static manifest, raw JSON (no {status,data}
#   envelope) — the only complete settings view (SiteSummary has no metadata block).


async def fetch_site_manifest(client: HaxcmsClient, site: str) -> dict[str, Any]:
    """GET /_sites/{site}/site.json -> the raw public manifest (no envelope to unwrap)."""
    response = await client.request("GET", f"/_sites/{quote(site, safe='')}/site.json", auth="none")
    return unwrap_full(response)


async def update_manifest(
    client: HaxcmsClient, site: str, details: dict[str, Any]
) -> dict[str, Any]:
    """PATCH site (scoped-details path) -> the FULL manifest.

    `details` must carry the `manifest` object (scoped detection requires it) with any of
    manifest.site['manifest-title'], manifest.site['manifest-metadata-site-homePageId'],
    manifest.seo['manifest-metadata-site-settings-sw'|'-forceUpgrade'] — and NO
    haxcms_form_id/haxcms_form_token keys (those select the unreachable form path).
    """
    body = {"site": {"name": site}, **details}
    response = await client.call(routes.update_site_summary(site), json=body, site=site)
    return unwrap_dict(response)


async def update_appearance(
    client: HaxcmsClient, site: str, theme: dict[str, Any]
) -> dict[str, Any]:
    """PATCH site/appearance -> {saved, appearance}.

    `theme` holds ONLY manifest-metadata-theme-* keys (element, variables-image/-imageAlt/
    -imageLink/-cssVariable/-palette/-icon, regions-header/-sidebarFirst/-sidebarSecond/
    -contentTop/-contentBottom/-footerPrimary/-footerSecondary); any other key is a 400.
    Region values are arrays of page ids; variables are strings ('' deletes the key).
    """
    body = {"site": {"name": site}, "manifest": {"theme": theme}}
    response = await client.call(routes.update_site_appearance(site), json=body, site=site)
    return unwrap_dict(response)


async def update_seo(
    client: HaxcmsClient,
    site: str,
    *,
    seo: dict[str, Any] | None = None,
    author: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """PATCH site/seo -> the FULL manifest.

    `seo` / `author` use the SHORT wrapper keys (seo.description/domain/logo/lang/gaID/
    private/canonical/pathauto/publishPagesOn; author.license/image/name/email/phone/
    location/website/website2/socialLink/socialLink2); only present keys are written.
    """
    body: dict[str, Any] = {"site": {"name": site}}
    if seo is not None:
        body["seo"] = seo
    if author is not None:
        body["author"] = author
    response = await client.call(routes.update_site_seo(site), json=body, site=site)
    return unwrap_dict(response)


async def update_editor(client: HaxcmsClient, site: str, audience: str) -> dict[str, Any]:
    """PATCH site/editor -> the FULL manifest (audience: 'novice' | 'expert')."""
    body = {"site": {"name": site}, "platform": {"audience": audience}}
    response = await client.call(routes.update_site_editor_settings(site), json=body, site=site)
    return unwrap_dict(response)


async def update_allowed_blocks(
    client: HaxcmsClient, site: str, allowed_blocks: list[str] | None
) -> dict[str, Any]:
    """PATCH site/blocks -> the FULL manifest (null = unrestricted; else the tag list)."""
    body = {"site": {"name": site}, "platform": {"allowedBlocks": allowed_blocks}}
    response = await client.call(routes.update_site_allowed_blocks(site), json=body, site=site)
    return unwrap_dict(response)


async def update_platform(
    client: HaxcmsClient, site: str, features: dict[str, bool]
) -> dict[str, Any]:
    """PATCH site/platform -> the FULL manifest.

    REPLACE semantics upstream: `features` must be the FULL merged flag set (strict JSON
    booleans), not just the changed keys — a partial payload wipes every unlisted flag.
    """
    body = {"site": {"name": site}, "platform": {"features": features}}
    response = await client.call(routes.update_site_platform(site), json=body, site=site)
    return unwrap_dict(response)


async def update_alternative_formats(
    client: HaxcmsClient, site: str, fmt: str | None = None
) -> dict[str, Any]:
    """POST site/updateAlternativeFormats -> {updated, site, format} (None = all formats)."""
    body: dict[str, Any] = {"site": {"name": site}}
    if fmt is not None:
        body["format"] = fmt
    response = await client.call(routes.update_site_alternative_formats(site), json=body, site=site)
    return unwrap_dict(response)


# --- Phase 8: exports (T8.2) -------------------------------------------------------------------
# Source-verified in ../haxcms-nodejs/src/siteRoutes/v1/exports.js + SiteRoutesMap.js:
# GET site/export/{format} sends a Content-Disposition attachment (RAW bytes, no envelope)
# for pdf/docx/epub/html and a DESCRIPTOR JSON for zip/markdown/skeleton; unsupported formats
# are 400 {data: {message, supportedFormats}}; conversion failures (pdf/docx — e.g. no Chrome
# for pdf) are JSON {status, data.message} at 502. GET items/{idOrSlug}/export/{format} is a
# binary download for ALL eight item formats. Both use the export timeout (rendering a whole
# site through Puppeteer/epub-gen is slow).


async def site_export(client: HaxcmsClient, site: str, format: str) -> bytes | dict[str, Any]:
    """GET site/export/{format} -> BYTES (pdf/docx/epub/html) or a DESCRIPTOR dict.

    The descriptor (zip/markdown/skeleton) is `{format, supportedFormats, export: {rel,
    mediaType, href, ...}, links}` — `export.href` names the route that really produces
    the bytes (system `download`/`download-skeleton` POSTs, or `content?mode=concat&
    format=md`). Discriminator: the Content-Type the server set (application/json vs the
    format's binary media type).
    """
    response = await client.call(
        routes.get_site_export(site, format),
        auth="bearer",
        timeout=client.settings.export_timeout_s,
        max_bytes=client.settings.download_max_mb * 1024 * 1024,  # streamed, capped
    )
    if response.status_code >= 400:
        raise error_from_response(response)
    if response.headers.get("content-type", "").startswith("application/json"):
        return unwrap_dict(response)
    return response.content


async def item_export(client: HaxcmsClient, site: str, id_or_slug: str, format: str) -> bytes:
    """GET items/{idOrSlug}/export/{format} -> RAW bytes for EVERY format.

    Formats: pdf|docx|html|md|json|yaml|xml|epub. json/yaml/xml serialize the item summary
    PLUS its `content`; md is turndown markdown under a `# {title}` heading; the
    Content-Disposition filename is the sanitized slug. Anonymous callers 404 on
    unpublished items — we send bearer, so unpublished items export too.
    """
    response = await client.call(
        routes.download_item_export(site, id_or_slug, format),
        auth="bearer",
        timeout=client.settings.export_timeout_s,
        max_bytes=client.settings.download_max_mb * 1024 * 1024,  # streamed, capped
    )
    if response.status_code >= 400:
        raise error_from_response(response)
    return response.content


async def site_markdown(client: HaxcmsClient, site: str) -> str:
    """GET content?mode=concat&format=md -> the whole site as concatenated markdown.

    This is the href the `site/export/markdown` descriptor points at; `format=md` selects
    the raw text/markdown representation (sendFormattedResponse's rawByFormat), NOT the
    JSON envelope.
    """
    response = await client.call(
        routes.list_content(site),
        params={"mode": "concat", "format": "md"},
        auth="bearer",
        timeout=client.settings.export_timeout_s,
        max_bytes=client.settings.download_max_mb * 1024 * 1024,  # streamed, capped
    )
    if response.status_code >= 400:
        raise error_from_response(response)
    return response.text


# --- jos.index entity records: templates and regions -------------------------------------------
# Saved Templates (haxtheweb/issues#3052) and Region records (haxtheweb/issues#3408) are records of
# the jos.index entity routes, /x/api/v1/entities/{type}[/{key}] (json-outline-schema
# ENTITIES.md#routes). `scope` rides the query string on every method; a POST/PUT body is the
# record ({title, order, metadata, content}) and nothing else. A host whose user scope is shared
# by every user (HAXiam) answers scope=user with 400 reason `scope-not-allowed`.

TEMPLATE_TYPE = "template"
REGION_TYPE = "region"


def scope_refused(response: Any) -> bool:
    """True when the host refused the scope itself (400 data.reason scope-not-allowed)."""
    if response.status_code != 400:
        return False
    try:
        data = response.json().get("data") or {}
    except ValueError:
        return False
    return isinstance(data, dict) and data.get("reason") == "scope-not-allowed"


async def list_records_raw(
    client: HaxcmsClient,
    site: str,
    entity_type: str,
    scope: str,
    filters: dict[str, str] | None = None,
) -> Any:
    """GET entities/{type}?scope= -> the raw response (callers check scope_refused)."""
    params: dict[str, Any] = {"scope": scope, "limit": 500}
    for field, value in (filters or {}).items():
        params[f"filter[{field}]"] = value
    return await client.call(
        routes.list_entity_records(site, entity_type), params=params, site=site
    )


async def get_record(
    client: HaxcmsClient, site: str, entity_type: str, scope: str, key: str
) -> dict[str, Any]:
    """GET entities/{type}/{key}?scope= -> the record with its sanitized `content`."""
    response = await client.call(
        routes.get_entity_record(site, entity_type, key), params={"scope": scope}, site=site
    )
    return unwrap_dict(response)


async def create_record(
    client: HaxcmsClient, site: str, entity_type: str, scope: str, record: dict[str, Any]
) -> dict[str, Any]:
    """POST entities/{type}?scope= -> the record as stored (id `<type>-<uuid>`)."""
    response = await client.call(
        routes.create_entity_record(site, entity_type),
        params={"scope": scope},
        json=record,
        site=site,
    )
    return unwrap_dict(response)


async def save_record(
    client: HaxcmsClient,
    site: str,
    entity_type: str,
    scope: str,
    key: str,
    record: dict[str, Any],
) -> dict[str, Any]:
    """PUT entities/{type}/{key}?scope= -> the record as stored (replaces it whole)."""
    response = await client.call(
        routes.save_entity_record(site, entity_type, key),
        params={"scope": scope},
        json=record,
        site=site,
    )
    return unwrap_dict(response)


async def delete_record(
    client: HaxcmsClient, site: str, entity_type: str, scope: str, key: str
) -> dict[str, Any]:
    """DELETE entities/{type}/{key}?scope= -> {type, scope, id} (also when nothing was there)."""
    response = await client.call(
        routes.delete_entity_record(site, entity_type, key), params={"scope": scope}, site=site
    )
    return unwrap_dict(response)


# --- theme settings (haxtheweb/issues#3467) ------------------------------------------------
# A theme's own settings form and this Site's values for it, kept in the Site's
# `_config/themes/<element>.json` (json-outline-schema ENTITIES.md, "Theme settings"). Reading
# is public; saving needs the site token. Reading a known theme with no form answers an empty
# form (200); an unknown theme is 404, and so is saving to a theme with no form.


async def get_theme_settings(client: HaxcmsClient, site: str, theme: str) -> dict[str, Any]:
    """GET themes/{themeName}/settings -> {theme, fields, values, saved}."""
    response = await client.call(routes.get_theme_settings(site, theme), site=site)
    return unwrap_dict(response)


async def save_theme_settings(
    client: HaxcmsClient, site: str, theme: str, values: dict[str, Any]
) -> dict[str, Any]:
    """POST themes/{themeName}/settings {values} -> {theme, fields, values, saved}."""
    response = await client.call(
        routes.save_theme_settings(site, theme), json={"values": values}, site=site
    )
    return unwrap_dict(response)


# --- Trash (deleted pages, kept 30 days) --------------------------------------------------


async def list_trash(client: HaxcmsClient, site: str) -> list[dict[str, Any]]:
    """GET trash -> `{items: [TrashEntry]}` newest first."""
    data = unwrap_dict(await client.call(routes.list_trash(site), site=site))
    items = data.get("items")
    return [entry for entry in items if isinstance(entry, dict)] if isinstance(items, list) else []


async def restore_trash_item(client: HaxcmsClient, site: str, trash_id: str) -> dict[str, Any]:
    """POST trash/{trashId}/restore -> the restored item record (a new commit)."""
    response = await client.call(
        routes.restore_trash_item(site, trash_id), json={"site": {"name": site}}, site=site
    )
    return unwrap_dict(response)


async def purge_trash_item(client: HaxcmsClient, site: str, trash_id: str) -> dict[str, Any]:
    """DELETE trash/{trashId} -> `{id}` of the entry deleted for good."""
    response = await client.call(
        routes.purge_trash_item(site, trash_id), json={"site": {"name": site}}, site=site
    )
    return unwrap_dict(response)


async def empty_trash(client: HaxcmsClient, site: str) -> dict[str, Any]:
    """DELETE trash -> `{purged}` (how many entries were deleted for good)."""
    response = await client.call(routes.empty_trash(site), json={"site": {"name": site}}, site=site)
    return unwrap_dict(response)


# --- Revision compare, site-wide replace, block usage, link checks, lineage --------------


async def compare_revisions(
    client: HaxcmsClient, site: str, id_or_slug: str, from_hash: str, to_hash: str
) -> dict[str, Any]:
    """GET items/{idOrSlug}/revisions/{from}/compare/{to} -> RevisionCompareRecord."""
    response = await client.call(
        routes.compare_item_revisions(site, id_or_slug, from_hash, to_hash), site=site
    )
    return unwrap_dict(response)


async def replace_content(
    client: HaxcmsClient,
    site: str,
    search: str,
    replace: str,
    *,
    node_ids: list[str],
    case_sensitive: bool,
) -> dict[str, Any]:
    """PATCH content (operation=replace) -> `{total, updatedItems, totalReplacements, items}`.

    The route refuses without `replaceConfirm`, and an empty `replace` (remove every match)
    without `replaceDestroyConfirm` as well; callers decide when to send them. `nodeIds`
    limits the pages touched (an EMPTY list means every page, so callers never send one).
    """
    body: dict[str, Any] = {
        "site": {"name": site},
        "operation": "replace",
        "search": search,
        "replace": replace,
        "replaceConfirm": True,
        "replaceDestroyConfirm": replace == "",
        "nodeIds": node_ids,
        "searchCaseSensitive": case_sensitive,
    }
    response = await client.call(routes.replace_content(site), json=body, site=site)
    return unwrap_dict(response)


async def block_usage(
    client: HaxcmsClient, site: str, tag: str, *, limit: int, offset: int
) -> dict[str, Any]:
    """GET blocks/{tag}/usage -> BlockUsageCollection `{block, count, total, page, items}`.

    Unpublished pages are only listed for an authenticated caller, so bearer is sent.
    """
    response = await client.call(
        routes.get_block_usage(site, tag),
        params={"page.limit": limit, "page.offset": offset},
        auth="bearer",
    )
    return unwrap_dict(response)


async def check_links(client: HaxcmsClient, site: str, links: list[str]) -> dict[str, Any]:
    """POST site/check-links -> LinkCheckCollection (up to 25 links, only links in the site)."""
    response = await client.call(
        routes.check_site_links(site), json={"site": {"name": site}, "links": links}, site=site
    )
    return unwrap_dict(response)


async def get_lineage(client: HaxcmsClient, site: str) -> dict[str, Any]:
    """GET lineage -> `{entries: [...]}` oldest first (kit-schema lineage entries)."""
    response = await client.call(routes.get_lineage(site), site=site)
    return unwrap_dict(response)


# --- Plugins (site scope) -----------------------------------------------------------------


async def list_plugins(client: HaxcmsClient, site: str) -> list[dict[str, Any]]:
    """GET plugins -> list of PluginRegistryEntry for this site."""
    response = await client.call(routes.list_site_plugins(site), site=site)
    return [entry for entry in unwrap_list(response) if isinstance(entry, dict)]


async def enable_plugin(
    client: HaxcmsClient, site: str, plugin: str, options: dict[str, Any] | None
) -> dict[str, Any]:
    """POST plugins/{plugin}/enable -> PluginToggleResult."""
    body: dict[str, Any] = {"site": {"name": site}}
    if options:
        body["options"] = options
    response = await client.call(routes.enable_site_plugin(site, plugin), json=body, site=site)
    return unwrap_dict(response)


async def disable_plugin(client: HaxcmsClient, site: str, plugin: str) -> dict[str, Any]:
    """POST plugins/{plugin}/disable -> PluginToggleResult."""
    response = await client.call(
        routes.disable_site_plugin(site, plugin), json={"site": {"name": site}}, site=site
    )
    return unwrap_dict(response)


async def get_plugin_settings(client: HaxcmsClient, site: str, plugin: str) -> dict[str, Any]:
    """GET plugins/{plugin}/settings -> PluginSettings (secrets come back as `{secret, set}`)."""
    response = await client.call(routes.get_site_plugin_settings(site, plugin), site=site)
    return unwrap_dict(response)


async def save_plugin_settings(
    client: HaxcmsClient, site: str, plugin: str, values: dict[str, Any]
) -> dict[str, Any]:
    """POST plugins/{plugin}/settings `{values}` -> PluginSettings as saved."""
    response = await client.call(
        routes.save_site_plugin_settings(site, plugin),
        json={"site": {"name": site}, "values": values},
        site=site,
    )
    return unwrap_dict(response)


# --- Operations plugins add (haxtheweb/issues#3524) ---------------------------------------


async def plugins_contract(client: HaxcmsClient, site: str) -> dict[str, Any]:
    """GET plugins/openapi.json -> the OpenAPI document (no envelope) of what the plugins that
    are ON for this site add to its API."""
    response = await client.call(routes.get_site_plugins_open_api_json(site), site=site)
    return unwrap_full(response)


async def call_plugin_operation(
    client: HaxcmsClient,
    site: str,
    method: str,
    path: str,
    *,
    query: dict[str, Any] | None = None,
    body: dict[str, Any] | None = None,
) -> Any:
    """Call one plugin operation -> its JSON answer as sent (plugins add no envelope).

    `path` is the site API path from the plugins' OpenAPI document with its parameters filled
    in (`services/plugin_operations.py` builds and checks it); there is no generated route
    because which operations exist depends on the plugins a site has on.
    """
    response = await client.request(
        method,
        f"/_sites/{q(site)}{path}",
        params=query or None,
        json=body,
        auth="bearer+site",
        site=site,
    )
    if response.status_code >= 400:
        raise error_from_response(response)
    try:
        return response.json()
    except ValueError as exc:
        raise HaxcmsMcpError(
            ErrorCode.UPSTREAM_ERROR, f"expected JSON from {response.request.url.path}"
        ) from exc
