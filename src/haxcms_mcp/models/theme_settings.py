"""Theme settings models (haxtheweb/issues#3467).

A theme can offer its own settings (a tagline, which flair to show): the form editors see
under Appearance, below the theme picker. A Site keeps its values per theme in its public
`_config/themes/<element>.json`, so they are cloned and published with it.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class ThemeSettingField(BaseModel):
    """One field of a theme's settings form."""

    property: str
    title: str = ""
    description: str = ""
    input_method: str = "textfield"
    options: dict[str, str] | None = None


class ThemeSettings(BaseModel):
    """A theme's form and the values in effect for this Site.

    `values` are the theme's defaults with what the Site saved over them; `saved` says
    whether the Site has saved any.
    """

    theme: str
    fields: list[ThemeSettingField] = []
    values: dict[str, Any] = {}
    saved: bool = False


def theme_settings_from_data(data: dict[str, Any]) -> ThemeSettings:
    fields = []
    for raw in data.get("fields") or []:
        if not isinstance(raw, dict) or not isinstance(raw.get("property"), str):
            continue
        options = raw.get("options")
        fields.append(
            ThemeSettingField(
                property=raw["property"],
                title=str(raw.get("title") or ""),
                description=str(raw.get("description") or ""),
                input_method=str(raw.get("inputMethod") or "textfield"),
                options={str(k): str(v) for k, v in options.items()}
                if isinstance(options, dict)
                else None,
            )
        )
    values = data.get("values")
    return ThemeSettings(
        theme=str(data.get("theme") or ""),
        fields=fields,
        values=values if isinstance(values, dict) else {},
        saved=bool(data.get("saved")),
    )
