"""Region record models (haxtheweb/issues#3408).

A Region record is content placed in a theme Region (header, sidebar, footer...): a title, the
HTML it shows, which Region, and where it shows (`everywhere`, on one `page`, or on a page and
its children, `pageAndChildren`). Records live in the Site's `_config`, not in the Manifest;
several can stack in one Region, in `order`.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel

RegionVisibility = Literal["everywhere", "page", "pageAndChildren"]


class RegionRecordSummary(BaseModel):
    """A Region record as listed: never its HTML."""

    id: str
    title: str
    region: str
    visibility: RegionVisibility = "everywhere"
    page: str | None = None
    order: int = 0


class RegionRecord(RegionRecordSummary):
    """One Region record with the sanitized HTML it shows."""

    html: str = ""


class RegionRecordList(BaseModel):
    records: list[RegionRecordSummary] = []
    total: int = 0


def region_from_record(record: dict[str, Any]) -> RegionRecord:
    metadata = record.get("metadata") or {}
    visibility = metadata.get("visibility")
    if visibility not in ("everywhere", "page", "pageAndChildren"):
        visibility = "everywhere"
    page = metadata.get("page")
    return RegionRecord(
        id=str(record.get("id") or ""),
        title=str(record.get("title") or ""),
        region=str(metadata.get("region") or ""),
        visibility=visibility,
        page=page if isinstance(page, str) and page else None,
        order=int(record.get("order") or 0),
        html=str(record.get("content") or ""),
    )
