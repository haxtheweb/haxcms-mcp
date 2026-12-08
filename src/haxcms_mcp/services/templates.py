"""Saved Templates (haxtheweb/issues#3052).

Templates are the reusable groups of blocks (or whole Pages) authors pick from the HAX
editor's Templates tab. They live outside `site.json`, as `template` entity records:
`site` scope in this Site's `_config`, `user` scope at the HAXcms level (My templates). A
host whose user scope is shared by every user (HAXiam, until haxtheweb/issues#2479) refuses
`user`; listing then skips it and saving there fails INVALID_ARGUMENT.
"""

from __future__ import annotations

from typing import Any

from haxcms_mcp.client import HaxcmsClient, site_api
from haxcms_mcp.client.envelope import error_from_response, unwrap_dict
from haxcms_mcp.errors import ErrorCode, HaxcmsMcpError
from haxcms_mcp.models.template import (
    Template,
    TemplateList,
    TemplateScope,
    TemplateSummary,
    template_from_record,
)
from haxcms_mcp.services.content.serializer import serialize_elements
from haxcms_mcp.services.content.service import fetch_page_body

SCOPES: tuple[TemplateScope, ...] = ("site", "user")
TYPES = ("page", "area")
MAX_TITLE = 200
MAX_DESCRIPTION = 500


def validate_scope(scope: str) -> TemplateScope:
    if scope not in SCOPES:
        raise HaxcmsMcpError(
            ErrorCode.INVALID_ARGUMENT,
            f"unknown template scope {scope!r}",
            hint="use 'site' (this Site's templates) or 'user' (My templates)",
        )
    return scope


def clean_title(title: str) -> str:
    value = (title or "").strip()
    if not value or len(value) > MAX_TITLE:
        raise HaxcmsMcpError(
            ErrorCode.INVALID_ARGUMENT,
            f"a template title is 1 to {MAX_TITLE} characters",
        )
    return value


async def list_templates(client: HaxcmsClient, site: str, scope: str | None = None) -> TemplateList:
    """Every Template in `scope`, or in both scopes this host keeps; never their HTML."""
    scopes = [validate_scope(scope)] if scope else list(SCOPES)
    kept: list[TemplateScope] = []
    found: list[TemplateSummary] = []
    for each in scopes:
        response = await site_api.list_records_raw(client, site, site_api.TEMPLATE_TYPE, each)
        if site_api.scope_refused(response) and scope is None:
            continue
        if response.status_code >= 400:
            raise error_from_response(response)
        data = unwrap_dict(response)
        kept.append(each)
        for record in data.get("items") or []:
            full = template_from_record(record, each)
            found.append(TemplateSummary(**full.model_dump(exclude={"html"})))
    return TemplateList(templates=found, scopes=kept, total=len(found))


async def get_template(client: HaxcmsClient, site: str, template_id: str, scope: str) -> Template:
    """One Template with its HTML."""
    the_scope = validate_scope(scope)
    record = await site_api.get_record(client, site, site_api.TEMPLATE_TYPE, the_scope, template_id)
    return template_from_record(record, the_scope)


async def save_template(
    client: HaxcmsClient,
    site: str,
    title: str,
    *,
    html: str | None = None,
    page: str | None = None,
    scope: str = "site",
    template_type: str | None = None,
    description: str | None = None,
) -> Template:
    """Save a new Template from `html` (a group of blocks) or a whole `page`.

    A Page brings every block but its page details (the page-break envelope), as
    templateType `page`; `html` is saved as templateType `area`. HAXcms sanitizes the HTML
    the same way it sanitizes page content.
    """
    the_scope = validate_scope(scope)
    the_title = clean_title(title)
    if (html is None) == (page is None):
        raise HaxcmsMcpError(
            ErrorCode.INVALID_ARGUMENT,
            "give exactly one of html (a group of blocks) or page (a whole Page)",
        )
    if page is not None:
        _item, elements = await fetch_page_body(client, site, page)
        content = serialize_elements(elements).strip()
        kind = "page"
    else:
        content = (html or "").strip()
        kind = "area"
    if not content:
        raise HaxcmsMcpError(ErrorCode.INVALID_ARGUMENT, "there is nothing to save")
    if template_type is not None:
        if template_type not in TYPES:
            raise HaxcmsMcpError(
                ErrorCode.INVALID_ARGUMENT,
                f"unknown template type {template_type!r}",
                hint="use 'page' or 'area'",
            )
        kind = template_type
    metadata: dict[str, Any] = {"templateType": kind}
    if description and description.strip():
        if len(description.strip()) > MAX_DESCRIPTION:
            raise HaxcmsMcpError(
                ErrorCode.INVALID_ARGUMENT,
                f"a template description is at most {MAX_DESCRIPTION} characters",
            )
        metadata["description"] = description.strip()
    record = await site_api.create_record(
        client,
        site,
        site_api.TEMPLATE_TYPE,
        the_scope,
        {"title": the_title, "metadata": metadata, "content": content},
    )
    return template_from_record(record, the_scope)


async def rename_template(
    client: HaxcmsClient, site: str, template_id: str, title: str, scope: str
) -> Template:
    """A new title; the HTML, order and metadata are saved as they were."""
    the_scope = validate_scope(scope)
    the_title = clean_title(title)
    current = await site_api.get_record(
        client, site, site_api.TEMPLATE_TYPE, the_scope, template_id
    )
    record = await site_api.save_record(
        client,
        site,
        site_api.TEMPLATE_TYPE,
        the_scope,
        template_id,
        {
            "title": the_title,
            "order": current.get("order") or 0,
            "metadata": current.get("metadata") or {},
            "content": current.get("content") or "",
        },
    )
    return template_from_record(record, the_scope)


async def delete_template(
    client: HaxcmsClient, site: str, template_id: str, scope: str
) -> dict[str, Any]:
    """Delete one Template; deleting one that isn't there is not an error."""
    the_scope = validate_scope(scope)
    data = await site_api.delete_record(
        client, site, site_api.TEMPLATE_TYPE, the_scope, template_id
    )
    return {"deleted": True, "id": data.get("id", template_id), "scope": the_scope}
