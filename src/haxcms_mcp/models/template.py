"""Saved Template models (haxtheweb/issues#3052).

A Template is a `template` record of the HAXcms entity routes: a title, a little metadata
and the HTML it stamps into a Page. `scope` says where it is kept: `site` (this Site's
public `_config`, cloned and published with it) or `user` (the HAXcms-level My templates).
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel

TemplateScope = Literal["site", "user"]
TemplateType = Literal["page", "area"]


class TemplateSummary(BaseModel):
    """A Template as listed: never its HTML."""

    id: str
    title: str
    scope: TemplateScope
    template_type: TemplateType = "area"
    description: str = ""
    tags: list[str] = []
    design_system: str | None = None


class Template(TemplateSummary):
    """One Template with the sanitized HTML it inserts."""

    html: str = ""


class TemplateList(BaseModel):
    """Every Template the Site can use; `scopes` are the scopes this host keeps."""

    templates: list[TemplateSummary] = []
    scopes: list[TemplateScope] = []
    total: int = 0


def template_from_record(record: dict[str, Any], scope: TemplateScope) -> Template:
    """A Template from an entity record (missing templateType reads as area)."""
    metadata = record.get("metadata") or {}
    template_type = "page" if metadata.get("templateType") == "page" else "area"
    tags = metadata.get("tags")
    return Template(
        id=str(record.get("id") or ""),
        title=str(record.get("title") or ""),
        scope=scope,
        template_type=template_type,
        description=str(metadata.get("description") or ""),
        tags=[str(tag) for tag in tags] if isinstance(tags, list) else [],
        design_system=metadata.get("designSystem")
        if isinstance(metadata.get("designSystem"), str)
        else None,
        html=str(record.get("content") or ""),
    )
