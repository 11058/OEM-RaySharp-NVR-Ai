"""Keep the last confirmed preset names without inventing camera positions."""

from __future__ import annotations

from typing import Any


def read_preset_slots(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Read named slots and fill missing slots from the older dwell-time array."""
    slots = {}
    named = data.get("preset_point_obj")
    if named is not None and not isinstance(named, list):
        raise ValueError("Invalid PTZ preset list from NVR")
    for index, item in enumerate(named or [], 1):
        if not isinstance(item, dict):
            raise ValueError("Invalid PTZ preset slot from NVR")
        no = item.get("no", index)
        if type(no) is not int or not 1 <= no <= 256:
            raise ValueError("Invalid PTZ preset number from NVR")
        if no == 256:  # Get can include slot 256, Control only accepts 1..255.
            continue
        if no in slots or not isinstance(item.get("add"), bool):
            raise ValueError("Invalid PTZ preset slot from NVR")
        slots[no] = {**item, "no": no}
    times = data.get("preset_point")
    if isinstance(times, list):
        for no, dwell in enumerate(times[:255], 1):
            if no not in slots and type(dwell) is int and 0 <= dwell <= 255:
                slots[no] = {"no": no, "add": dwell > 0}
    if not slots:
        raise ValueError("Регистратор не вернул список точек PTZ")
    return [slots[no] for no in sorted(slots)]


def reconcile_presets(raw: Any, saved: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Merge a fresh NVR response with the last confirmed metadata.

    A missing point is retained as stale, never as an operable position.  The
    NVR API does not provide pan/tilt/zoom coordinates, so this cache cannot
    restore a point erased in the camera.
    """
    known = {p["no"]: {"no": p["no"], "name": p["name"], "set": True}
             for p in saved if isinstance(p, dict) and isinstance(p.get("no"), int)
             and isinstance(p.get("name"), str) and p.get("set") is True}
    if not isinstance(raw, list) or not raw:
        return ([{**p, "stale": True} for p in known.values()], list(known.values()))
    current = []
    for index, item in enumerate(raw, 1):
        if not isinstance(item, dict) or not isinstance(item.get("add"), bool):
            raise ValueError("Invalid PTZ preset list from NVR")
        no = item.get("no", index)
        if not isinstance(no, int) or not 1 <= no <= 255:
            raise ValueError("Invalid PTZ preset number from NVR")
        if item["add"]:
            p = {"no": no, "name": str(item.get("name") or "").strip() or known.get(no, {}).get("name", ""), "set": True}
            known[no] = p
            current.append({**p, "stale": False})
        elif no in known:
            current.append({**known[no], "stale": True})
        else:
            current.append({"no": no, "name": str(item.get("name") or "").strip(), "set": False, "stale": False})
    seen = {p["no"] for p in current}
    current.extend({**p, "stale": True} for no, p in known.items() if no not in seen)
    return current, sorted(known.values(), key=lambda p: p["no"])
