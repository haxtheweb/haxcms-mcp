"""Models for site upkeep: trash, archived sites, jobs, plugins, link checks, lineage,
revision compares, site-wide replace and block usage (haxtheweb/issues#3553).

Every model maps the camelCase HAXcms record to snake_case in `from_api`, like the rest of
`models/`. They double as the tools' output schemas (`tools/_common.output_schema_for`).
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


def _str(value: Any) -> str:
    return value if isinstance(value, str) else ""


def _opt_str(value: Any) -> str | None:
    return value if isinstance(value, str) else None


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _int(value: Any) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def _opt_int(value: Any) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


# --- Trash -----------------------------------------------------------------------------------


class TrashEntry(BaseModel):
    """One deleted page kept in the site's trash (30 days, outside the served site)."""

    id: str = Field("", description="Trash entry id: pass it to restore_deleted_page")
    item_id: str = Field("", description="The page's id before it was deleted")
    title: str = ""
    slug: str = ""
    parent: str | None = None
    deleted_at: int = Field(0, description="Unix time the page was deleted")
    deleted_by: str = ""
    via: str = Field("", description="deleteNode (one page) or saveOutline (bulk save)")

    @classmethod
    def from_api(cls, record: dict[str, Any]) -> TrashEntry:
        return cls(
            id=_str(record.get("id")),
            item_id=_str(record.get("itemId")),
            title=_str(record.get("title")),
            slug=_str(record.get("slug")),
            parent=_opt_str(record.get("parent")),
            deleted_at=_int(record.get("deletedAt")),
            deleted_by=_str(record.get("deletedBy")),
            via=_str(record.get("via")),
        )


class TrashList(BaseModel):
    site: str
    count: int
    items: list[TrashEntry]


class TrashPurge(BaseModel):
    site: str
    purged: int = Field(description="Trash entries deleted for good")
    trash_ids: list[str] = Field(default_factory=list)


# --- Archived sites ---------------------------------------------------------------------------


class ArchivedSite(BaseModel):
    model_config = ConfigDict(extra="allow")

    archived_name: str = Field("", description="Folder in the archive: pass it to restore")
    name: str = Field("", description="The machine name it comes back under")
    title: str = ""
    description: str = ""

    @classmethod
    def from_api(cls, record: dict[str, Any]) -> ArchivedSite:
        metadata = _dict(record.get("metadata"))
        site_meta = _dict(metadata.get("site"))
        return cls(
            archived_name=_str(record.get("archivedName")),
            name=_str(site_meta.get("name")) or _str(record.get("name")),
            title=_str(record.get("title")),
            description=_str(record.get("description")),
        )


class ArchivedSiteList(BaseModel):
    count: int
    sites: list[ArchivedSite]


class SiteRestore(BaseModel):
    name: str
    archived_name: str
    detail: str


# --- Jobs --------------------------------------------------------------------------------------


class JobProgress(BaseModel):
    done: int = 0
    total: int | None = None


class Job(BaseModel):
    """A long-running job the caller started (site download, exports, Waypoint beams)."""

    id: str = ""
    kind: str = ""
    state: str = Field("", description="queued, working, done, failed or cancelled")
    steps: list[str] = Field(default_factory=list)
    step: str | None = None
    progress: JobProgress | None = None
    result: dict[str, Any] | None = Field(None, description="What a done job produced")
    error: str | None = None
    cancel_requested: bool = False
    created_at: str | None = None
    started_at: str | None = None
    finished_at: str | None = None

    @classmethod
    def from_api(cls, record: dict[str, Any]) -> Job:
        progress = record.get("progress")
        result = record.get("result")
        steps = record.get("steps")
        return cls(
            id=_str(record.get("id")),
            kind=_str(record.get("kind")),
            state=_str(record.get("state")),
            steps=[s for s in steps if isinstance(s, str)] if isinstance(steps, list) else [],
            step=_opt_str(record.get("step")),
            progress=(
                JobProgress(done=_int(progress.get("done")), total=_opt_int(progress.get("total")))
                if isinstance(progress, dict)
                else None
            ),
            result=result if isinstance(result, dict) else None,
            error=_opt_str(record.get("error")),
            cancel_requested=bool(record.get("cancelRequested")),
            created_at=_opt_str(record.get("createdAt")),
            started_at=_opt_str(record.get("startedAt")),
            finished_at=_opt_str(record.get("finishedAt")),
        )


class JobList(BaseModel):
    count: int
    jobs: list[Job]


# --- Plugins -------------------------------------------------------------------------------


class Plugin(BaseModel):
    """One installed plugin as the site's registry reports it."""

    id: str = ""
    title: str = ""
    description: str | None = None
    version: str | None = None
    kind: str = ""
    status: str = Field(
        "",
        description="available (installed, off), active, inactive (on, a requirement unmet), "
        "failed or refused",
    )
    reason: str | None = None
    enabled: bool = False
    required: bool = False
    locked: bool = Field(False, description="The deployment keeps it on or off")
    blocked: bool = Field(False, description="The deployment refuses it")
    settings_form: bool = Field(False, description="It has settings (get_plugin_settings)")
    enable_options: list[dict[str, Any]] = Field(
        default_factory=list, description="Choices asked once when it is turned on"
    )
    dependencies: list[str] = Field(default_factory=list)
    unmet: list[Any] = Field(default_factory=list)

    @classmethod
    def from_api(cls, record: dict[str, Any]) -> Plugin:
        options = record.get("enableOptions")
        deps = record.get("dependencies")
        unmet = record.get("unmet")
        return cls(
            id=_str(record.get("id")),
            title=_str(record.get("title")),
            description=_opt_str(record.get("description")),
            version=_opt_str(record.get("version")),
            kind=_str(record.get("kind")),
            status=_str(record.get("status")),
            reason=_opt_str(record.get("reason")),
            enabled=bool(record.get("enabled")),
            required=bool(record.get("required")),
            locked=bool(record.get("locked")),
            blocked=bool(record.get("blocked")),
            settings_form=bool(record.get("settingsForm")),
            enable_options=(
                [o for o in options if isinstance(o, dict)] if isinstance(options, list) else []
            ),
            dependencies=(
                [d if isinstance(d, str) else str(d.get("id", "")) for d in deps if d]
                if isinstance(deps, list)
                else []
            ),
            unmet=unmet if isinstance(unmet, list) else [],
        )


class PluginList(BaseModel):
    site: str
    count: int
    plugins: list[Plugin]


class PluginToggle(BaseModel):
    site: str
    id: str
    status: str
    options: dict[str, Any] | None = None


class PluginSettings(BaseModel):
    """A plugin's settings form and the values in effect (secrets are never returned)."""

    site: str
    id: str
    scope: str = ""
    status: str = ""
    fields: list[dict[str, Any]] = Field(default_factory=list)
    values: dict[str, Any] = Field(
        default_factory=dict,
        description="A secret field is `{secret: true, set: true|false}`, never the value",
    )
    unmet: list[Any] = Field(default_factory=list)


# --- Site checks ---------------------------------------------------------------------------


class LinkCheckResult(BaseModel):
    href: str = ""
    state: str = Field("", description="ok, redirected, broken, check (open it) or skipped")
    reason: str = ""
    status: int | None = None
    final_url: str = ""
    cached: bool = False


class LinkCheck(BaseModel):
    site: str
    count: int
    checked: int
    cached: int
    deferred: int
    not_sent: list[str] = Field(
        default_factory=list, description="Links past the 25-per-call limit, not checked"
    )
    results: list[LinkCheckResult]


class Lineage(BaseModel):
    site: str
    count: int
    entries: list[dict[str, Any]] = Field(
        description="Oldest first; the last entry is the site this one was made from"
    )


class RevisionFieldChange(BaseModel):
    field: str = ""
    from_value: str = ""
    to_value: str = ""


class RevisionCompare(BaseModel):
    node_id: str = ""
    node_slug: str = ""
    node_title: str = ""
    from_hash: str = ""
    to_hash: str = ""
    content_changed: bool = False
    from_content: str = ""
    to_content: str = ""
    detail_changes: list[RevisionFieldChange] = Field(default_factory=list)


class ReplacedPage(BaseModel):
    id: str = ""
    title: str = ""
    slug: str = ""
    replacements: int = 0


class SiteReplace(BaseModel):
    site: str
    applied: bool = Field(description="False: a preview, nothing was changed")
    search: str
    replace: str
    pages: list[ReplacedPage] = Field(
        description="Applied: pages rewritten; preview: pages whose content matches"
    )
    total_replacements: int = 0
    skipped_locked: list[str] = Field(
        default_factory=list, description="Locked pages left untouched (ids)"
    )


class BlockUsagePage(BaseModel):
    id: str = ""
    title: str = ""
    slug: str = ""
    published: bool | None = None


class BlockUsage(BaseModel):
    site: str
    block: str
    count: int
    total: int
    pages: list[BlockUsagePage]
