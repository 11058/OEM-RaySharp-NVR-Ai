"""Preset metadata survives partial responses without inventing positions."""

import pytest

from conftest import load_module

reconcile = load_module("preset_cache").reconcile_presets


def test_fresh_camera_points_are_saved():
    current, saved = reconcile([
        {"no": 1, "name": "двор", "add": True},
        {"no": 2, "name": "шлагбаум", "add": True},
        {"no": 3, "name": "point3", "add": False},
    ], [])
    assert [p["name"] for p in saved] == ["двор", "шлагбаум"]
    assert [p["stale"] for p in current] == [False, False, False]


def test_empty_or_partial_response_retains_unavailable_points():
    saved = [{"no": 1, "name": "двор", "set": True}, {"no": 2, "name": "ворота", "set": True}]
    current, retained = reconcile(None, saved)
    assert retained == saved
    assert all(p["stale"] for p in current)
    current, retained = reconcile([{"no": 1, "name": "point1", "add": False}], saved)
    assert retained == saved
    assert {p["no"] for p in current if p["stale"]} == {1, 2}


def test_reappearance_and_rename_update_saved_metadata():
    saved = [{"no": 1, "name": "двор", "set": True}]
    current, retained = reconcile([{"no": 1, "name": "Ворота", "add": True}], saved)
    assert current == [{"no": 1, "name": "Ворота", "set": True, "stale": False}]
    assert retained == [{"no": 1, "name": "Ворота", "set": True}]


def test_malformed_response_cannot_erase_cache():
    with pytest.raises(ValueError):
        reconcile([{"no": 1, "add": "false"}], [{"no": 1, "name": "двор", "set": True}])
