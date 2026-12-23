"""Unit tests for the create-site payload builder (PLAN Phase 2 T2.6).

The exact blank and skeleton payloads are regression-goldened in
tests/regression/test_p02_snapshots.py; these tests assert the structural rules.
"""

from __future__ import annotations

from typing import Any, cast

import pytest

from haxcms_mcp.services.sites import build_create_payload, build_home_item

pytestmark = pytest.mark.unit


def test_blank_payload_defaults_send_no_build() -> None:
    # no first-page arguments: HAXcms gives the site its default first page
    payload = build_create_payload("demo", home_id="item-home-fixed")
    assert payload == {
        "site": {
            "name": "demo",
            "description": "",
            "theme": "clean-one",
            "license": "by-sa",
            "domain": None,
        }
    }


def test_blank_payload_with_a_first_page_title_builds_one_home_item() -> None:
    payload = build_create_payload("demo", first_page_title="Home", home_id="item-home-fixed")
    build = payload["build"]
    assert build["type"] == "skeleton"
    assert build["structure"] == "from-skeleton"
    assert "skeletonMachineName" not in build
    assert len(build["items"]) == 1
    item = build["items"][0]
    assert item["id"] == "item-home-fixed"
    assert item["title"] == "Home"
    assert item["slug"] == "home"
    assert item["order"] == 0
    assert item["parent"] is None
    assert item["indent"] == 0
    assert item["content"] == "<p></p>"  # PLAN T2.3 default
    assert item["metadata"]["published"] is True


def test_blank_payload_custom_first_page_and_license() -> None:
    payload = build_create_payload(
        "demo",
        description="A course",
        theme="clean-portfolio",
        license="by-nc",
        first_page_title="Welcome",
        first_page_content="<p>Hello</p>",
        home_id="item-home-fixed",
    )
    site = payload["site"]
    assert site["description"] == "A course"
    assert site["theme"] == "clean-portfolio"
    assert site["license"] == "by-nc"
    item = payload["build"]["items"][0]
    assert item["title"] == "Welcome"
    assert item["slug"] == "welcome"
    assert item["content"] == "<p>Hello</p>"


def test_skeleton_payload_has_no_items() -> None:
    payload = build_create_payload("demo", skeleton="online-course-clean-one")
    build = payload["build"]
    assert build["type"] == "skeleton"
    assert build["structure"] == "from-skeleton"
    assert build["skeletonMachineName"] == "online-course-clean-one"
    assert "items" not in build


def test_home_item_id_is_random_by_default() -> None:
    first = build_home_item("Home", "<p></p>")
    second = build_home_item("Home", "<p></p>")
    assert first["id"].startswith("item-home-")
    assert first["id"] != second["id"]


@pytest.mark.parametrize(
    ("title", "slug"),
    [
        ("Home", "home"),
        ("Welcome", "welcome"),
        ("Lesson 1: Introduction", "lesson-1-introduction"),
        ("  Spaced  Out  ", "spaced-out"),
        ("???", "home"),  # nothing slugifiable falls back to home
        ("Ünïcode Title", "n-code-title"),
    ],
)
def test_home_item_slugifies_the_title(title: str, slug: str) -> None:
    assert build_home_item(title, "<p></p>")["slug"] == slug


def test_skeleton_payload_carries_kit_answers() -> None:
    # haxtheweb/issues#3434: a Kit's answers ride along with the skeleton name
    payload = build_create_payload(
        "demo",
        skeleton="team-kit",
        choices={"team": "Biology", "pages": ["news"], "labs": True},
    )
    build = payload["build"]
    assert build["skeletonMachineName"] == "team-kit"
    assert build["choices"] == {"team": "Biology", "pages": ["news"], "labs": True}
    assert "items" not in build


def test_choices_only_go_with_a_skeleton() -> None:
    payload = build_create_payload("demo", skeleton="team-kit")
    assert "choices" not in payload["build"]
    blank = build_create_payload("demo", first_page_title="Home", choices={"team": "x"})
    assert "choices" not in blank["build"]


def test_skeleton_payload_carries_the_plugins_kept() -> None:
    # haxtheweb/issues#3521: an empty list turns none on; left out, the Kit decides
    def build(plugins: list[str] | None) -> dict[str, Any]:
        payload = build_create_payload("demo", skeleton="team-kit", plugins=plugins)
        return cast(dict[str, Any], payload["build"])

    assert build(["feeds"])["plugins"] == ["feeds"]
    assert build([])["plugins"] == []
    assert "plugins" not in build(None)
    blank = build_create_payload("demo", first_page_title="Home", plugins=["feeds"])
    assert "plugins" not in blank["build"]
