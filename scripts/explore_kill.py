"""Show the compact shape of one kill / damage / ability event (keys only, no full dumps)."""

import json
import os
import sys
from pathlib import Path

import zstandard

DATA = Path(os.environ.get("STL_DATA_DIR", Path(__file__).resolve().parents[2] / "stl-hackathon-2026-grid-starter"))


def shape(obj, depth=0, max_depth=6):
    if depth >= max_depth:
        return "…"
    if isinstance(obj, dict):
        return {k: shape(v, depth + 1, max_depth) for k, v in list(obj.items())[:25]}
    if isinstance(obj, list):
        return [shape(obj[0], depth + 1, max_depth), f"(len {len(obj)})"] if obj else []
    return obj if isinstance(obj, (int, float, bool)) or obj is None else str(obj)[:40]


def main() -> None:
    sid = sys.argv[1]
    want = sys.argv[2:] or ["player-killed-player", "player-damaged-player", "player-used-ability"]
    seen = set()
    path = DATA / "val" / f"events_{sid}_grid.jsonl.zst"
    with zstandard.open(path, "rt", encoding="utf-8") as f:
        for i, line in enumerate(f):
            env = json.loads(line)
            for e in env["events"]:
                if e["type"] in want and e["type"] not in seen and i > 400:
                    seen.add(e["type"])
                    out = {k: e[k] for k in ("type", "action", "includesFullState")}
                    out["actor"] = shape(e.get("actor"), max_depth=4)
                    out["target"] = shape(e.get("target"), max_depth=4)
                    ss = e.get("seriesState") or {}
                    g = (ss.get("games") or [{}])[-1]
                    team = (g.get("teams") or [{}])[0]
                    pl = (team.get("players") or [{}])[0]
                    out["ss_game_keys"] = sorted(g.keys())
                    out["ss_player"] = shape(pl, max_depth=3)
                    out["delta"] = shape(e.get("seriesStateDelta"), max_depth=7)
                    print(json.dumps(out, indent=1)[:4000])
                    print("=" * 60)
            if len(seen) == len(want):
                return


if __name__ == "__main__":
    main()
