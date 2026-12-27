"""Minimap images and game-to-minimap coordinates, from the public valorant-api.com map list.

Images are downloaded on first use into ``cache/`` (git-ignored) instead of being committed.
"""

from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "cache"
API = "https://valorant-api.com/v1/maps"


@dataclass(frozen=True)
class MapInfo:
    name: str
    x_mult: float
    x_add: float
    y_mult: float
    y_add: float
    icon_url: str
    callouts: tuple[tuple[str, float, float], ...] = ()

    def callout(self, x: float, y: float) -> str:
        """Name of the nearest map callout, e.g. 'A Long'."""
        if not self.callouts:
            return ""
        name, _, _ = min(self.callouts, key=lambda c: (c[1] - x) ** 2 + (c[2] - y) ** 2)
        return name

    def to_uv(self, x: float, y: float) -> tuple[float, float]:
        """Game units (cm) -> minimap position in [0, 1], origin top-left.

        valorant-api's multipliers are defined with the game's axes swapped:
        the image's horizontal axis comes from game y and the vertical from game x.
        """
        return y * self.x_mult + self.x_add, x * self.y_mult + self.y_add


def _fetch_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=30) as resp:
        return json.load(resp)


def _callout_name(c: dict) -> str:
    region, sup = c.get("regionName", ""), c.get("superRegionName", "")
    if sup in ("A", "B", "C") and not region.startswith(sup):
        return f"{sup} {region}"
    return region


@lru_cache(maxsize=1)
def all_maps() -> dict[str, MapInfo]:
    CACHE.mkdir(exist_ok=True)
    cached = CACHE / "maps.json"
    if not cached.exists():
        cached.write_text(json.dumps(_fetch_json(API)), encoding="utf-8")
    data = json.loads(cached.read_text(encoding="utf-8"))["data"]
    out = {}
    for m in data:
        if not m.get("xMultiplier") or not m.get("displayIcon"):
            continue
        out[m["displayName"].lower()] = MapInfo(
            name=m["displayName"], x_mult=m["xMultiplier"], x_add=m["xScalarToAdd"],
            y_mult=m["yMultiplier"], y_add=m["yScalarToAdd"], icon_url=m["displayIcon"],
            callouts=tuple(
                (_callout_name(c), c["location"]["x"], c["location"]["y"]) for c in m.get("callouts") or []
            ),
        )
    return out


def get_map(name: str) -> MapInfo:
    return all_maps()[name.lower()]


def minimap_path(name: str) -> Path:
    info = get_map(name)
    path = CACHE / f"minimap_{info.name.lower()}.png"
    if not path.exists():
        CACHE.mkdir(exist_ok=True)
        req = urllib.request.Request(info.icon_url, headers={"User-Agent": "c9-scout"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            path.write_bytes(resp.read())
    return path
