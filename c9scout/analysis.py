"""Tendency finding: where a team places utility, with the evidence behind each pattern."""

from __future__ import annotations

import math
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN

from c9scout.maps import get_map

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("STL_DATA_DIR", ROOT.parent / "stl-hackathon-2026-grid-starter"))
DERIVED = ROOT / "derived"

# Utility that stays where it is placed, so the cast position is close to where it sits.
PLACEABLE = {
    "trapwire": "Cypher trapwire", "spycam": "Cypher camera", "cyber-cage": "Cypher cage",
    "alarmbot": "Killjoy alarmbot", "turret": "Killjoy turret", "nanoswarm": "Killjoy nanoswarm",
    "trademark": "Chamber trip", "rendezvous": "Chamber teleport",
    "sonic-sensor": "Deadlock sensor", "barrier-mesh": "Deadlock wall",
    "shear": "Vyse wall", "razorvine": "Vyse razorvine",
    "chokehold": "Veto chokehold", "crosscut": "Veto crosscut",
    "toxic-screen": "Viper wall", "poison-cloud": "Viper orb", "stim-beacon": "Brimstone beacon",
}
TIME_WINDOWS = {
    "setup (buy phase)": (-60, 0), "0-20s": (0, 20), "20-40s": (20, 40), "40s+": (40, 150),
}
CLUSTER_RADIUS_CM = 350


@lru_cache(maxsize=1)
def games() -> pd.DataFrame:
    g = pd.read_csv(DATA / "meta" / "games.csv", dtype=str)
    g = g[(g["title"] == "val") & (g["session_valid"].str.lower() != "false")]
    g["started_at"] = pd.to_datetime(g["started_at"], utc=True, errors="coerce")
    return g[["series_id", "game_id", "map", "patch", "started_at", "team1_id", "team1_name", "team2_id", "team2_name"]]


@lru_cache(maxsize=1)
def teams() -> pd.DataFrame:
    t = pd.read_csv(DATA / "meta" / "teams.csv", dtype=str)
    return t[t["title"] == "val"][["team_id", "name", "series_count"]]


@lru_cache(maxsize=None)
def table(name: str) -> pd.DataFrame:
    df = pd.read_parquet(DERIVED / f"{name}.parquet")
    if "t" in df.columns:
        df = df[(df["t"] > -90) & (df["t"] < 150)]
    return df.merge(games()[["game_id", "map", "started_at"]], on="game_id", how="inner")


def team_rounds(team_id: str, map_name: str, side: str) -> pd.DataFrame:
    """Rounds the team played on this map and side."""
    r = table("rounds")
    col = "def_team_id" if side == "defender" else "atk_team_id"
    return r[(r[col] == team_id) & (r["map"] == map_name)]


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, (c - m) / d), min(1.0, (c + m) / d)


@dataclass
class Spot:
    map: str
    side: str
    label: str  # what is placed, e.g. "Cypher trapwire"
    callout: str
    x: float
    y: float
    rounds_with: int
    rounds_total: int
    games: int
    players: str
    median_t: float
    points: np.ndarray

    @property
    def rate(self) -> float:
        return self.rounds_with / self.rounds_total if self.rounds_total else 0.0

    @property
    def ci(self) -> tuple[float, float]:
        return wilson(self.rounds_with, self.rounds_total)

    def sentence(self, team: str) -> str:
        lo, hi = self.ci
        return (
            f"{team} sets {self.label} at {self.callout or 'this spot'} on {self.map.title()} "
            f"in {self.rate:.0%} of {self.side} rounds ({self.rounds_with}/{self.rounds_total} rounds, "
            f"{self.games} maps; likely range {lo:.0%}-{hi:.0%}), usually {_when(self.median_t)}."
        )


def _when(t: float) -> str:
    if t < 0:
        return "during the buy phase"
    return f"about {t:.0f}s into the round"


def utility_spots(
    team_id: str, map_name: str, side: str, abilities: set[str] | None = None,
    window: tuple[float, float] | None = None, min_rate: float = 0.15, games_ids: set[str] | None = None,
) -> list[Spot]:
    rounds = team_rounds(team_id, map_name, side)
    if games_ids is not None:
        rounds = rounds[rounds["game_id"].isin(games_ids)]
    n_rounds = len(rounds)
    if n_rounds == 0:
        return []
    c = table("casts")
    c = c[(c["team_id"] == team_id) & (c["map"] == map_name) & (c["side"] == side)]
    c = c[c["ability"].isin(abilities or PLACEABLE.keys())]
    c = c[c.set_index(["game_id", "round"]).index.isin(rounds.set_index(["game_id", "round"]).index)]
    if window:
        c = c[(c["t"] >= window[0]) & (c["t"] < window[1])]
    if c.empty:
        return []
    info = get_map(map_name)
    names = table_player_names()
    spots: list[Spot] = []
    for ability, grp in c.groupby("ability"):
        xy = grp[["x", "y"]].to_numpy()
        labels = DBSCAN(eps=CLUSTER_RADIUS_CM, min_samples=max(3, int(0.05 * n_rounds))).fit_predict(xy)
        grp = grp.assign(cluster=labels)
        for cl, pts in grp[grp["cluster"] >= 0].groupby("cluster"):
            k = pts[["game_id", "round"]].drop_duplicates().shape[0]
            if k / n_rounds < min_rate:
                continue
            cx, cy = pts["x"].median(), pts["y"].median()
            top_players = pts["player_id"].map(names).value_counts().head(2)
            spots.append(Spot(
                map=map_name, side=side, label=PLACEABLE.get(ability, ability),
                callout=info.callout(cx, cy), x=cx, y=cy, rounds_with=k, rounds_total=n_rounds,
                games=pts["game_id"].nunique(),
                players=", ".join(f"{p} ({n})" for p, n in top_players.items()),
                median_t=float(pts["t"].median()), points=pts[["x", "y"]].to_numpy(),
            ))
    return sorted(spots, key=lambda s: s.rate, reverse=True)


@lru_cache(maxsize=1)
def _player_names() -> dict[str, str]:
    p = pd.read_csv(DATA / "meta" / "players.csv", dtype=str)
    p = p[p["title"] == "val"]
    return dict(zip(p["player_id"], p["name"]))


def table_player_names() -> dict[str, str]:
    return _player_names()
