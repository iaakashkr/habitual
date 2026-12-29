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
REPEAT_RADIUS_CM = 500
# Small samples overstate habits. The forecast for the next map pulls a team's rate toward the
# league rate at the same spot: (k + PRIOR_ROUNDS * league) / (n + PRIOR_ROUNDS), then blends
# TEAM_WEIGHT of that with the league rate. Both were fitted on the backtest (c9scout/backtest.py).
PRIOR_ROUNDS = 10
TEAM_WEIGHT = 0.7


def forecast(k: int, n: int, league: float) -> float:
    if n == 0:
        return league
    return TEAM_WEIGHT * (k + PRIOR_ROUNDS * league) / (n + PRIOR_ROUNDS) + (1 - TEAM_WEIGHT) * league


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
    maps = games()[["game_id", "map", "started_at"]].rename(columns={"started_at": "map_date"})
    return df.merge(maps, on="game_id", how="inner")


PISTOL_ROUNDS = {1, 13}
# Round types from the team's total loadout value when the buy phase ends. The thresholds are
# ours (GRID has no economy label): pistol rounds first, then eco < 7,500, force < 19,000.
ECONOMY_TYPES = ("pistol", "eco", "force", "full")
ECO_MAX, FORCE_MAX = 7_500, 19_000


@lru_cache(maxsize=1)
def round_economy() -> pd.DataFrame:
    """One row per team per round: game_id, round, team_id, loadout, economy."""
    pr = table("player_rounds").drop_duplicates(["game_id", "round", "player_id"])
    total = pr.groupby(["game_id", "round", "team_id"], as_index=False)["loadout"].sum()
    total["economy"] = np.select(
        [total["round"].isin(PISTOL_ROUNDS), total["loadout"] < ECO_MAX, total["loadout"] < FORCE_MAX],
        ["pistol", "eco", "force"],
        "full",
    )
    return total


def team_rounds(team_id: str, map_name: str, side: str, economy: str | None = None) -> pd.DataFrame:
    """Rounds the team played on this map and side, optionally only one round type."""
    r = table("rounds")
    col = "def_team_id" if side == "defender" else "atk_team_id"
    r = r[(r[col] == team_id) & (r["map"] == map_name)]
    if economy:
        eco = round_economy()
        eco = eco[(eco["team_id"] == team_id) & (eco["economy"] == economy)]
        r = r.merge(eco[["game_id", "round"]], on=["game_id", "round"])
    return r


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
    league: float = 0.0  # how often other teams use this utility at this spot

    @property
    def expected(self) -> float:
        """Forecast share of rounds for the team's next map here."""
        return forecast(self.rounds_with, self.rounds_total, self.league)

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
            f"{self.games} maps; likely range {lo:.0%}-{hi:.0%}), usually {_when(self.median_t)}. "
            f"Forecast for the next map: {self.expected:.0%} (league average here: {self.league:.0%})."
        )


def _when(t: float) -> str:
    if t < 0:
        return "during the buy phase"
    return f"about {t:.0f}s into the round"


@lru_cache(maxsize=64)
def _league(map_name: str, side: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """All teams' placeable casts and rounds on one map and side."""
    c = table("casts")
    c = c[(c["map"] == map_name) & (c["side"] == side) & c["ability"].isin(PLACEABLE)]
    r = table("rounds")
    col = "def_team_id" if side == "defender" else "atk_team_id"
    r = r[r["map"] == map_name][["game_id", "round", col]].rename(columns={col: "team_id"})
    return c[["game_id", "round", "team_id", "ability", "x", "y"]], r


def league_rate(exclude_team: str, map_name: str, side: str, ability: str, x: float, y: float) -> float:
    """Share of other teams' rounds with this ability used within REPEAT_RADIUS_CM of (x, y)."""
    casts, rounds = _league(map_name, side)
    rounds = rounds[rounds["team_id"] != exclude_team]
    if rounds.empty:
        return 0.0
    near = casts[(casts["team_id"] != exclude_team) & (casts["ability"] == ability)
                 & ((casts["x"] - x) ** 2 + (casts["y"] - y) ** 2 <= REPEAT_RADIUS_CM**2)]
    return near[["game_id", "round"]].drop_duplicates().shape[0] / len(rounds)


def utility_spots(
    team_id: str, map_name: str, side: str, abilities: set[str] | None = None,
    window: tuple[float, float] | None = None, min_rate: float = 0.15, games_ids: set[str] | None = None,
    economy: str | None = None,
) -> list[Spot]:
    rounds = team_rounds(team_id, map_name, side, economy)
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
        for _, pts in grp[grp["cluster"] >= 0].groupby("cluster"):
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
                league=league_rate(team_id, map_name, side, ability, cx, cy),
            ))
    return sorted(spots, key=lambda s: s.rate, reverse=True)


@dataclass
class OperatorProfile:
    map: str
    side: str
    rounds_total: int
    op_rounds: int
    holders: list[tuple[str, int]]  # (player name, rounds holding the Operator)
    spots: list[Spot]
    kills: pd.DataFrame

    @property
    def buy_rate(self) -> float:
        return self.op_rounds / self.rounds_total if self.rounds_total else 0.0

    def sentences(self, team: str) -> list[str]:
        if not self.op_rounds:
            return [f"{team} did not buy an Operator on {self.side} {self.map.title()} in this sample."]
        lo, hi = wilson(self.op_rounds, self.rounds_total)
        main, n = self.holders[0]
        out = [
            f"{team} has an Operator in {self.buy_rate:.0%} of non-pistol {self.side} rounds on "
            f"{self.map.title()} ({self.op_rounds}/{self.rounds_total}; likely range {lo:.0%}-{hi:.0%}). "
            f"Main holder: {main} ({n / self.op_rounds:.0%} of those rounds)."
        ]
        for s in self.spots[:3]:
            lo, hi = s.ci
            out.append(
                f"{s.label} holds {s.callout} in {s.rate:.0%} of Operator rounds ({s.rounds_with}/{s.rounds_total}; "
                f"{lo:.0%}-{hi:.0%})."
            )
        return out


def operator_profile(
    team_id: str, map_name: str, side: str, window: tuple[float, float] = (0, 20),
    games_ids: set[str] | None = None, economy: str | None = None,
) -> OperatorProfile:
    rounds = team_rounds(team_id, map_name, side, economy)
    rounds = rounds[~rounds["round"].isin(PISTOL_ROUNDS)]
    if games_ids is not None:
        rounds = rounds[rounds["game_id"].isin(games_ids)]
    keys = rounds.set_index(["game_id", "round"]).index
    pr = table("player_rounds")
    pr = pr[(pr["team_id"] == team_id) & pr["has_operator"]].drop_duplicates(["game_id", "round", "player_id"])
    pr = pr[pr.set_index(["game_id", "round"]).index.isin(keys)]
    op_round_keys = pr[["game_id", "round"]].drop_duplicates()
    names = table_player_names()
    holders = _display_player_names(pr["player_id"], names).value_counts()
    pos = table("op_positions")
    pos = pos.merge(pr[["game_id", "round", "player_id"]], on=["game_id", "round", "player_id"])
    pos = pos[(pos["t"] >= window[0]) & (pos["t"] < window[1])]
    info = get_map(map_name)
    spots: list[Spot] = []
    n_op = len(op_round_keys)
    if not pos.empty and n_op:
        # One point per round and player: where they spent the window (median position).
        per_round = pos.groupby(["game_id", "round", "player_id"])[["x", "y"]].median().reset_index()
        labels = DBSCAN(eps=450, min_samples=max(3, int(0.08 * n_op))).fit_predict(per_round[["x", "y"]].to_numpy())
        per_round["cluster"] = labels
        for _, pts in per_round[per_round["cluster"] >= 0].groupby("cluster"):
            k = pts[["game_id", "round"]].drop_duplicates().shape[0]
            cx, cy = pts["x"].median(), pts["y"].median()
            top = _display_player_names(pts["player_id"], names).value_counts().head(2)
            spots.append(Spot(
                map=map_name, side=side, label=top.index[0], callout=info.callout(cx, cy), x=cx, y=cy,
                rounds_with=k, rounds_total=n_op, games=pts["game_id"].nunique(),
                players=", ".join(f"{p} ({n})" for p, n in top.items()), median_t=float(sum(window) / 2),
                points=pts[["x", "y"]].to_numpy(),
            ))
        spots.sort(key=lambda s: s.rate, reverse=True)
    k = table("kills")
    k = k[(k["killer_team_id"] == team_id) & (k["map"] == map_name) & (k["weapon"] == "operator")]
    k = k[k.set_index(["game_id", "round"]).index.isin(keys)]
    return OperatorProfile(
        map=map_name, side=side, rounds_total=len(rounds), op_rounds=n_op,
        holders=list(holders.items()), spots=spots, kills=k,
    )


@lru_cache(maxsize=1)
def _player_names() -> dict[str, str]:
    p = pd.read_csv(DATA / "meta" / "players.csv", dtype=str)
    p = p[p["title"] == "val"]
    return dict(zip(p["player_id"], p["name"], strict=True))


def table_player_names() -> dict[str, str]:
    return _player_names()


def _display_player_names(player_ids: pd.Series, names: dict[str, str]) -> pd.Series:
    return player_ids.map(names).astype(object).fillna(player_ids)
