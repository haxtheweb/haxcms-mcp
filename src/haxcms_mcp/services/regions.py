"""Region records (haxtheweb/issues#3408).

Regions hold region records: content placed in a theme Region and shown everywhere, on one
Page, or on a Page and its children. They are `region` records of the jos.index entity
routes, kept in the Site's `_config` (site scope only). The page-based regions of the
Manifest (`metadata.theme.regions`) are retired upstream; HAXcms moves any it still finds to
records on the next write.
"""

from __future__ import annotations

from typing import Any

from haxcms_mcp.client import HaxcmsClient, site_api
from haxcms_mcp.client.envelope import unwrap_dict
from haxcms_mcp.errors import ErrorCode, HaxcmsMcpError
from haxcms_mcp.models.region import (
    RegionRecord,
    RegionRecordList,
    RegionRecordSummary,
    region_from_record,
)
from haxcms_mcp.services.pages import find_page
from haxcms_mcp.services.settings import validate_region

SCOPE = "site"
VISIBILITIES = ("everywhere", "page", "pageAndChildren")
MAX_TITLE = 200


async def list_regions(
    client: HaxcmsClient, site: str, region: str | None = None
) -> RegionRecordList:
    """Every Region record (optionally only one Region's), without their HTML."""
    filters = {"metadata.region": validate_region(region)} if region else None
    response = await site_api.list_records_raw(client, site, site_api.REGION_TYPE, SCOPE, filters)
    data = unwrap_dict(response)
    records = [
        RegionRecordSummary(**region_from_record(item).model_dump(exclude={"html"}))
        for item in data.get("items") or []
    ]
    return RegionRecordList(records=records, total=len(records))


async def get_region(client: HaxcmsClient, site: str, region_id: str) -> RegionRecord:
    record = await site_api.get_record(client, site, site_api.REGION_TYPE, SCOPE, region_id)
    return region_from_record(record)


async def save_region(
    client: HaxcmsClient,
    site: str,
    *,
    title: str,
    html: str,
    region: str,
    visibility: str = "everywhere",
    page: str | None = None,
    order: int | None = None,
    region_id: str | None = None,
) -> RegionRecord:
    """Add a Region record, or replace the one at `region_id`.

    `visibility` `everywhere` shows it on every Page (no `page`); `page` and
    `pageAndChildren` need `page` (an id or slug, resolved to its id).
    """
    the_title = (title or "").strip()
    if not the_title or len(the_title) > MAX_TITLE:
        raise HaxcmsMcpError(
            ErrorCode.INVALID_ARGUMENT, f"a region record title is 1 to {MAX_TITLE} characters"
        )
    the_region = validate_region(region)
    if visibility not in VISIBILITIES:
        raise HaxcmsMcpError(
            ErrorCode.INVALID_ARGUMENT,
            f"unknown visibility {visibility!r}",
            hint=f"use one of {', '.join(VISIBILITIES)}",
        )
    page_id: str | None = None
    if visibility == "everywhere":
        if page:
            raise HaxcmsMcpError(
                ErrorCode.INVALID_ARGUMENT,
                "visibility 'everywhere' takes no page",
                hint="use visibility 'page' or 'pageAndChildren' to tie it to a page",
            )
    else:
        if not page:
            raise HaxcmsMcpError(
                ErrorCode.INVALID_ARGUMENT, f"visibility {visibility!r} needs a page"
            )
        item = await find_page(client, site, page.strip())
        page_id = item.id
    metadata: dict[str, Any] = {"region": the_region, "visibility": visibility}
    if page_id:
        metadata["page"] = page_id
    record: dict[str, Any] = {"title": the_title, "metadata": metadata, "content": html or ""}
    if region_id:
        if order is None:
            current = await site_api.get_record(
                client, site, site_api.REGION_TYPE, SCOPE, region_id
            )
            order = int(current.get("order") or 0)
        record["order"] = order
        saved = await site_api.save_record(
            client, site, site_api.REGION_TYPE, SCOPE, region_id, record
        )
    else:
        if order is not None:
            record["order"] = order
        saved = await site_api.create_record(client, site, site_api.REGION_TYPE, SCOPE, record)
    return region_from_record(saved)


async def delete_region(client: HaxcmsClient, site: str, region_id: str) -> dict[str, Any]:
    data = await site_api.delete_record(client, site, site_api.REGION_TYPE, SCOPE, region_id)
    return {"deleted": True, "id": data.get("id", region_id)}
