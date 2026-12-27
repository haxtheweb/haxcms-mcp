"""Operations that plugins offer to agents (haxtheweb/issues#3524).

A plugin adds routes to a site's API and marks the ones agents may use with
`x-hax-mcp: true`. HAXcms describes the routes of the plugins that are ON in one OpenAPI
document, so nothing here names a plugin: turning a plugin on adds its operations, turning it
off takes them away, and a plugin written tomorrow works without a haxcms-mcp release.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Final

from haxcms_mcp.client import HaxcmsClient, site_api
from haxcms_mcp.errors import ErrorCode, HaxcmsMcpError
from haxcms_mcp.generated.route import q
from haxcms_mcp.models.plugin_operations import (
    PluginOperation,
    PluginOperationList,
    PluginOperationResult,
    PluginParameter,
)
from haxcms_mcp.services.locks import site_lock

_READ_VERBS: Final = frozenset({"get"})
_WRITE_VERBS: Final = frozenset({"post", "put", "patch", "delete"})
# Security: the document comes from the site, and its paths are sent with the caller's tokens.
# A path is used only when it is that plugin's own, in plain characters, with no dot segment.
_PATH_RE: Final = re.compile(r"^/x/api/v1/plugins/([a-z0-9][a-z0-9_-]{0,99})(/[A-Za-z0-9_.{}-]+)+$")
_PLACEHOLDER_RE: Final = re.compile(r"\{([^{}]+)\}")


@dataclass(frozen=True)
class _Offered:
    """An operation with what it takes to call it."""

    record: PluginOperation
    method: str
    path: str
    path_params: frozenset[str]


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _text(value: Any) -> str:
    return value if isinstance(value, str) else ""


def _offered(path: str, verb: str, op: dict[str, Any]) -> _Offered | None:
    match = _PATH_RE.match(path)
    name = _text(op.get("operationId"))
    writes = verb in _WRITE_VERBS
    if (
        match is None
        or not name
        or op.get("x-hax-mcp") is not True
        or not (writes or verb in _READ_VERBS)
        or any(part in {".", ".."} for part in path.split("/"))
    ):
        return None
    params: list[PluginParameter] = []
    in_path: set[str] = set(_PLACEHOLDER_RE.findall(path))
    raw = op.get("parameters")
    for entry in raw if isinstance(raw, list) else []:
        param = _dict(entry)
        if param.get("in") not in ("path", "query") or not _text(param.get("name")):
            continue
        params.append(
            PluginParameter(
                name=param["name"],
                required=param["in"] == "path" or param.get("required") is True,
                description=_text(param.get("description")) or None,
                type_schema=_dict(param.get("schema")),
            )
        )
    known = {p.name for p in params}
    params += [PluginParameter(name=n, required=True) for n in sorted(in_path - known)]
    content = _dict(_dict(op.get("requestBody")).get("content"))
    body = _dict(content.get("application/json")).get("schema")
    return _Offered(
        PluginOperation(
            plugin=match.group(1),
            operation=name,
            summary=_text(op.get("summary")) or _text(op.get("description")),
            writes=writes,
            params=params,
            body=body if isinstance(body, dict) else None,
        ),
        verb.upper(),
        path,
        frozenset(in_path),
    )


async def _all_offered(client: HaxcmsClient, site: str) -> list[_Offered]:
    document = await site_api.plugins_contract(client, site)
    found = [
        _offered(path, verb, _dict(op))
        for path, verbs in _dict(document.get("paths")).items()
        for verb, op in _dict(verbs).items()
    ]
    return sorted(
        (o for o in found if o is not None), key=lambda o: (o.record.plugin, o.record.operation)
    )


async def list_operations(
    client: HaxcmsClient, site: str, *, plugin: str | None
) -> PluginOperationList:
    records = [o.record for o in await _all_offered(client, site)]
    if plugin:
        records = [r for r in records if r.plugin == plugin]
    return PluginOperationList(site=site, count=len(records), operations=records)


def _plain(name: str, value: Any) -> str:
    """A path or query value as text; anything but text, a number or true/false is refused."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str | int | float):
        return str(value)
    raise HaxcmsMcpError(
        ErrorCode.INVALID_ARGUMENT, f"params.{name} must be text, a number or true/false"
    )


async def call_operation(
    client: HaxcmsClient,
    site: str,
    plugin: str,
    operation: str,
    *,
    writes: bool,
    params: dict[str, Any] | None,
    body: dict[str, Any] | None = None,
) -> PluginOperationResult:
    offered = next(
        (
            o
            for o in await _all_offered(client, site)
            if o.record.plugin == plugin and o.record.operation == operation
        ),
        None,
    )
    if offered is None:
        raise HaxcmsMcpError(
            ErrorCode.NOT_FOUND,
            f"plugin {plugin!r} offers no operation {operation!r} to agents on this site",
            hint="call list_plugin_operations; a plugin that is off offers nothing",
        )
    # Read-Only Mode lets read_plugin_operation through, so a write must never pass there
    if offered.record.writes is not writes:
        tool = "run_plugin_operation" if offered.record.writes else "read_plugin_operation"
        raise HaxcmsMcpError(ErrorCode.INVALID_ARGUMENT, f"{operation} is called with {tool}")
    given = {k: v for k, v in (params or {}).items() if v is not None}
    known = {p.name for p in offered.record.params}
    unknown = sorted(set(given) - known)
    missing = sorted(p.name for p in offered.record.params if p.required and p.name not in given)
    if unknown or missing:
        problem = (
            f"unknown params: {', '.join(unknown)}"
            if unknown
            else f"missing params: {', '.join(missing)}"
        )
        raise HaxcmsMcpError(
            ErrorCode.INVALID_ARGUMENT,
            problem,
            hint=f"{operation} takes: {', '.join(sorted(known)) or 'none'}",
        )
    path = _PLACEHOLDER_RE.sub(lambda m: q(_plain(m[1], given[m[1]])), offered.path)
    query = {k: _plain(k, v) for k, v in given.items() if k not in offered.path_params}
    if writes:
        async with site_lock(site):
            result = await site_api.call_plugin_operation(
                client, site, offered.method, path, query=query, body=body or {}
            )
    else:
        result = await site_api.call_plugin_operation(
            client, site, offered.method, path, query=query
        )
    return PluginOperationResult(site=site, plugin=plugin, operation=operation, result=result)
