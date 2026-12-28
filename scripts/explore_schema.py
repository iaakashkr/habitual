"""Print the shape of one VALORANT series: event types, which events carry positions, state keys."""

import csv
import json
import os
import sys
from collections import Counter
from pathlib import Path

import zstandard

DATA = Path(os.environ.get("STL_DATA_DIR", Path(__file__).resolve().parents[2] / "stl-hackathon-2026-grid-starter"))


def read(path: Path):
    with zstandard.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            yield json.loads(line)


def main() -> None:
    with open(DATA / "val" / "series.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    print("series:", len(rows), "| columns:", list(rows[0]))
    c9 = [r for r in rows if "Cloud9" in r["teams"]]
    print("cloud9 series:", len(c9), "| events:", Counter(r["event"] for r in c9).most_common(8))
    sid = sys.argv[1] if len(sys.argv) > 1 else c9[-1]["series_id"]
    row = next(r for r in rows if r["series_id"] == sid)
    print("using", sid, row["event"], row["teams"])

    types = Counter()
    with_pos = Counter()
    player_state_keys = Counter()
    game_keys = Counter()
    sample_pos = {}
    last_full: dict = {}
    for env in read(DATA / row["file"]):
        for e in env["events"]:
            t = e["type"]
            types[t] += 1
            for side in ("actor", "target"):
                st = (e.get(side) or {}).get("state") or {}
                if "position" in st:
                    with_pos[f"{t}:{side}"] += 1
                    sample_pos.setdefault(t, st["position"])
                if (e.get(side) or {}).get("type") == "player":
                    player_state_keys.update(st.keys())
            if e.get("includesFullState") and e.get("seriesState", {}).get("games"):
                g = e["seriesState"]["games"][-1]
                game_keys.update(g.keys())
                last_full = e["seriesState"]

    print("\nTOP EVENT TYPES:")
    for t, n in types.most_common(45):
        print(f"  {n:7d} {t}")
    print("\nEVENTS CARRYING POSITIONS:")
    for t, n in with_pos.most_common(20):
        print(f"  {n:7d} {t}")
    print("\nplayer state keys:", sorted(player_state_keys))
    print("game keys:", sorted(game_keys))
    g = last_full["games"][0]
    print("map:", g.get("map"))
    seg = (g.get("segments") or [{}])[0]
    print("segment keys:", sorted(seg.keys()))
    p = g["teams"][0]["players"][0]
    print("full-state player keys:", sorted(p.keys()))
    print("inventory sample:", json.dumps(p.get("inventory"))[:300])
    print("abilities sample:", json.dumps(p.get("abilities"))[:300])


if __name__ == "__main__":
    main()
