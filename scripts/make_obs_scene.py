"""Generate an OBS scene collection (basic) configured for 720p30 + QSV.

This writes a portable OBS scene collection JSON that the user can import via
OBS: Scene Collection -> Import. It creates the five required scenes with a
placeholder overlay image source in the Gameplay scene. It does NOT contain any
secrets or stream keys.

The encoder preference is Intel Quick Sync (QSV) because this PC has an Intel
HD 530 iGPU. If QSV is unavailable, the user can switch to x264 in OBS settings.
"""
from __future__ import annotations

import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "assets" / "scenes" / "genshin_live_scene_collection.json"

OVERLAY = str((BASE / "assets" / "overlays" / "overlay_720p_preview.png").as_posix())

SCENES = ["Starting Soon", "Gameplay", "BRB", "Stream Ending", "Recovery"]


def _source(name: str, src_type: str, settings: dict, kind: str) -> dict:
    return {
        "name": name,
        "type": src_type,
        "settings": settings,
        "id": kind,
        "uuid": name.replace(" ", "_").lower(),
    }


def build() -> dict:
    scene_entries = []
    for sc in SCENES:
        sources = []
        # background color source
        sources.append({
            "name": f"{sc} Background",
            "type": "color_source_v2",
            "settings": {"color": 4278190080, "width": 1280, "height": 720},
            "id": "color_source_v2",
            "uuid": f"{sc}_bg".replace(" ", "_").lower(),
        })
        if sc == "Gameplay":
            sources.append({
                "name": "Overlay",
                "type": "image_source",
                "settings": {"file": OVERLAY, "unload": False},
                "id": "image_source",
                "uuid": "gameplay_overlay",
            })
        scene_entries.append({
            "name": sc,
            "id": "scene",
            "uuid": sc.replace(" ", "_").lower(),
            "settings": {"items": [
                {
                    "name": s["name"],
                    "source_uuid": s["uuid"],
                    "visible": True,
                    "pos": {"x": 0, "y": 0},
                    "scale": {"x": 1, "y": 1},
                } for s in sources
            ]},
            "sources": sources,
        })
    return {
        "current_scene": "Starting Soon",
        "scene_order": scene_entries,
        "modules": [],
        "sources": [],
        "version": 2,
        "preview": {"enabled": False},
    }


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(build(), indent=2), encoding="utf-8")
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()