"""Turn the GRID VALORANT feeds + ability supplements into small local tables.

Output goes to ``derived/`` (git-ignored: it is derived from licensed data).

Tables
------
rounds        one row per round: start (end of buy phase), winner, attacking/defending team
player_rounds one row per player per round: team, side, agent, weapons at round start
kills         killer/victim positions, weapon, seconds into the round
casts         ability casts with precise 3D position + aim (from the supplement)
op_positions  positions of players who started the round with an Operator/Odin
"""

from __future__ import annotations

import csv
import json
import os
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

import pandas as pd
import pyarrow.parquet  # noqa: F401  (fail at start, not after the whole run, if parquet support is broken)
import zstandard

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("STL_DATA_DIR", ROOT.parent / "stl-hackathon-2026-grid-starter"))
OUT = ROOT / "derived"

SNIPERS = {"operator", "outlaw", "marshal"}
HEAVY = {"odin", "ares"}
SIDEARMS = {"classic", "shorty", "frenzy", "ghost", "sheriff", "bandit"}
NOT_WEAPONS = {"lightshield", "heavyshield", "regenshield", "spike", "knife", "melee"}


def read(path: Path) -> Iterator[dict]:
    with zstandard.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            yield json.loads(line)


def ts(value: str) -> float:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()


def _game(state: dict) -> dict | None:
    games = state.get("games") or []
    return games[-1] if games else None


def _weapon_items(player: dict) -> list[str]:
    items = ((player.get("inventory") or {}).get("items")) or []
    return [i["id"] for i in items if i.get("id") and i["id"] not in NOT_WEAPONS]


def parse_series(series_id: str, feed: str, supplement: str | None) -> dict[str, list[dict]]:
    rounds: dict[tuple[str, int], dict] = {}
    player_rounds: list[dict] = []
    kills: list[dict] = []
    op_positions: list[dict] = []
    rolled_back: set[str] = set()

    cur_game: str | None = None
    cur_round = 0
    round_start: float | None = None
    player_info: dict[str, dict] = {}  # player_id -> team/side/agent for the current round
    holders: set[str] = set()  # players holding an Operator/Odin this round
    last_pos_t: dict[str, float] = {}

    def round_key() -> tuple[str, int] | None:
        return (cur_game, cur_round) if cur_game and cur_round else None

    for env in read(DATA / feed):
        t_env = ts(env["occurredAt"])
        for e in env["events"]:
            etype = e["type"]
            if etype == "series-!started-game":
                rolled_back.add(str((e.get("target") or {}).get("id")))
                continue
            if "-!" in etype:
                continue

            if etype == "series-started-game":
                cur_game = str(e["target"]["id"])
                cur_round = 0
                round_start = None
                continue

            if etype == "game-started-round":
                game_id = str(e["actor"]["id"])
                cur_game = game_id
                cur_round = int(e["target"]["state"]["sequenceNumber"])
                round_start = None
                holders = set()
                player_info = {}
                last_pos_t = {}
                rounds[(game_id, cur_round)] = {
                    "series_id": series_id, "game_id": game_id, "round": cur_round,
                    "started_at": t_env, "action_start": None, "ended_at": None,
                    "winner_team_id": None, "win_type": None,
                    "atk_team_id": None, "def_team_id": None,
                }
                continue

            if etype == "round-ended-freezetime" and e.get("includesFullState"):
                key = round_key()
                game = _game(e.get("seriesState") or {})
                if not key or not game:
                    continue
                round_start = t_env
                rounds[key]["action_start"] = t_env
                for team in game.get("teams") or []:
                    side = team.get("side")
                    if side == "attacker":
                        rounds[key]["atk_team_id"] = str(team["id"])
                    elif side == "defender":
                        rounds[key]["def_team_id"] = str(team["id"])
                    for p in team.get("players") or []:
                        weapons = _weapon_items(p)
                        agent = (p.get("character") or {}).get("id")
                        pid = str(p["id"])
                        player_info[pid] = {"team_id": str(team["id"]), "side": side, "agent": agent}
                        has_op = "operator" in weapons
                        has_heavy = any(w in HEAVY for w in weapons)
                        if has_op or has_heavy:
                            holders.add(pid)
                        primary = next((w for w in weapons if w not in SIDEARMS), None)
                        player_rounds.append({
                            "series_id": series_id, "game_id": cur_game, "round": cur_round,
                            "player_id": pid, "team_id": str(team["id"]), "side": side, "agent": agent,
                            "primary": primary, "has_operator": has_op, "has_heavy": has_heavy,
                            "loadout": p.get("loadoutValue"), "money": p.get("money"),
                        })
                continue

            if etype == "team-won-round":
                key = round_key()
                if key and key in rounds:
                    rounds[key]["winner_team_id"] = str(e["actor"]["id"])
                    rounds[key]["win_type"] = (((e["actor"].get("stateDelta") or {}).get("round")) or {}).get("winType")
                continue

            if etype == "game-ended-round":
                key = round_key()
                if key and key in rounds:
                    rounds[key]["ended_at"] = t_env
                continue

            key = round_key()
            if not key or round_start is None:
                continue
            t_round = t_env - round_start

            if etype == "player-killed-player":
                a, v = e["actor"], e["target"]
                ag = ((a.get("state") or {}).get("game")) or {}
                vg = ((v.get("state") or {}).get("game")) or {}
                weapon = next(iter(((((a.get("stateDelta") or {}).get("round")) or {}).get("weaponKills")) or {}), None)
                kpos, vpos = ag.get("position") or {}, vg.get("position") or {}
                kills.append({
                    "series_id": series_id, "game_id": cur_game, "round": cur_round, "t": t_round,
                    "killer_id": str(a["id"]), "killer_team_id": (a.get("state") or {}).get("teamId"),
                    "killer_side": (a.get("state") or {}).get("side"),
                    "victim_id": str(v["id"]), "victim_team_id": (v.get("state") or {}).get("teamId"),
                    "victim_side": (v.get("state") or {}).get("side"), "weapon": weapon,
                    "kx": kpos.get("x"), "ky": kpos.get("y"), "vx": vpos.get("x"), "vy": vpos.get("y"),
                })

            if holders:
                game = _game(e.get("seriesState") or {})
                for team in (game or {}).get("teams") or []:
                    for p in team.get("players") or []:
                        pid = str(p.get("id"))
                        pos = p.get("position")
                        if pid in holders and pos and p.get("alive", True) is not False:
                            if t_round - last_pos_t.get(pid, -99) < 0.5:
                                continue
                            last_pos_t[pid] = t_round
                            info = player_info.get(pid, {})
                            op_positions.append({
                                "series_id": series_id, "game_id": cur_game, "round": cur_round, "t": t_round,
                                "player_id": pid, "team_id": info.get("team_id"), "side": info.get("side"),
                                "x": pos.get("x"), "y": pos.get("y"),
                            })

    casts: list[dict] = []
    if supplement:
        by_game: dict[str, list[dict]] = defaultdict(list)
        for r in rounds.values():
            if r["action_start"] is not None:
                by_game[r["game_id"]].append(r)
        for rs in by_game.values():
            rs.sort(key=lambda rnd_: rnd_["started_at"])
        info_by_round = defaultdict(dict)
        for pr in player_rounds:
            info_by_round[(pr["game_id"], pr["round"])][pr["player_id"]] = pr
        for c in read(DATA / supplement):
            gid = str(c.get("game_id"))
            t_c = ts(c["occurred_at"])
            rnd = None
            for r in by_game.get(gid, []):
                if r["started_at"] <= t_c and (r["ended_at"] is None or t_c <= r["ended_at"] + 1):
                    rnd = r
            if rnd is None:
                continue
            q = c.get("quality")
            frame = c.get("interpolated")
            if q == "gap_exceeded":
                fb, fa = c.get("frame_before"), c.get("frame_after")
                frame = min((f for f in (fb, fa) if f), key=lambda f: abs(f["offset_ms"]), default=None)
            if not frame:
                continue
            pos, view = frame.get("position") or {}, frame.get("view") or {}
            fb, fa = c.get("frame_before") or {}, c.get("frame_after") or {}
            gap = (fa.get("offset_ms", 0) - fb.get("offset_ms", 0)) if fb and fa else None
            info = info_by_round[(gid, rnd["round"])].get(str(c.get("player_id")), {})
            casts.append({
                "series_id": series_id, "game_id": gid, "round": rnd["round"],
                "t": t_c - rnd["action_start"], "player_id": str(c.get("player_id")),
                "team_id": info.get("team_id"), "side": info.get("side"), "agent": info.get("agent"),
                "ability": c.get("ability"), "slot": c.get("slot"), "in_grid": c.get("in_grid"),
                "quality": q, "low_rate": gap is not None and gap > 600,
                "x": pos.get("x"), "y": pos.get("y"), "z": pos.get("z"),
                "view_x": view.get("x"), "view_y": view.get("y"), "view_z": view.get("z"),
            })

    def keep(rows: list[dict]) -> list[dict]:
        return [row for row in rows if row["game_id"] not in rolled_back]

    return {
        "rounds": keep(list(rounds.values())),
        "player_rounds": keep(player_rounds),
        "kills": keep(kills),
        "casts": keep(casts),
        "op_positions": keep(op_positions),
    }


def _work(row: dict[str, Any]) -> dict[str, list[dict]]:
    return parse_series(row["series_id"], row["file"], row.get("ability_supplement") or None)


def main(limit: int | None = None) -> None:
    with open(DATA / "val" / "series.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if limit:
        rows = rows[-limit:]
    tables: dict[str, list[dict]] = defaultdict(list)
    failures = []
    workers = int(os.environ.get("ETL_WORKERS", max(1, (os.cpu_count() or 2) // 2)))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(_work, r): r["series_id"] for r in rows}
        for i, fut in enumerate(as_completed(futures), 1):
            try:
                for name, part in fut.result().items():
                    tables[name].extend(part)
            except Exception as exc:  # keep going, report at the end
                failures.append((futures[fut], repr(exc)[:200]))
            if i % 100 == 0:
                print(f"{i}/{len(rows)} series", flush=True)
    OUT.mkdir(exist_ok=True)
    for name, part in tables.items():
        df = pd.DataFrame(part)
        df.to_parquet(OUT / f"{name}.parquet", index=False)
        print(f"{name}: {len(df):,} rows")
    if failures:
        print("FAILED:", len(failures), failures[:5])


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else None)
