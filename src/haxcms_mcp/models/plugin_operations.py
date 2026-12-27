"""Operations that plugins offer to agents (haxtheweb/issues#3524)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class PluginParameter(BaseModel):
    name: str
    required: bool = False
    description: str | None = None
    # the plugin's own JSON Schema, passed on as it is
    type_schema: dict[str, Any] = Field(
        default_factory=dict, description="JSON Schema of the value, as the plugin wrote it"
    )


class PluginOperation(BaseModel):
    """One operation a plugin that is on offers to agents."""

    plugin: str
    operation: str
    summary: str = ""
    writes: bool = Field(
        False, description="false: read_plugin_operation; true: run_plugin_operation"
    )
    params: list[PluginParameter] = Field(
        default_factory=list, description="What goes in `params`, by name"
    )
    body: dict[str, Any] | None = Field(
        None, description="JSON Schema of `body`; absent when the operation takes none"
    )


class PluginOperationList(BaseModel):
    site: str
    count: int
    operations: list[PluginOperation]


class PluginOperationResult(BaseModel):
    site: str
    plugin: str
    operation: str
    result: Any = Field(None, description="The plugin's answer, as it sent it")
