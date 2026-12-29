"""Do utility tendencies from earlier maps predict the next map?

For every team/map/side with enough history, spots are learned from all earlier maps only, then
checked on the team's next map on that map. A spot "repeats" in a round if the team casts the same
ability within REPEAT_RADIUS_CM of the spot's centre. Baseline: how often the average team uses
that same ability at that same spot, which is what a coach would guess without scouting.
"""

from __future__ import annotations

import sys

import pandas as pd

from c9scout.analysis import DERIVED, PLACEABLE, REPEAT_RADIUS_CM, games, table, team_rounds, utility_spots

MIN_TRAIN_MAPS = 2


def _rate_near(casts: pd.DataFrame, rounds: pd.DataFrame, ability: str, x: float, y: float) -> float:
    if rounds.empty:
        return float("nan")
    near = casts[(casts["ability"] == ability) & ((casts["x"] - x) ** 2 + (casts["y"] - y) ** 2 <= REPEAT_RADIUS_CM**2)]
    k = near[["game_id", "round"]].drop_duplicates().merge(rounds[["game_id", "round"]]).shape[0]
    return k / len(rounds)


def run(max_cases: int | None = None) -> pd.DataFrame:
    g = games()
    casts = table("casts")
    rounds = table("rounds")
    rows = []
    long = pd.concat([
        g.rename(columns={"team1_id": "team_id"})[["game_id", "map", "started_at", "team_id"]],
        g.rename(columns={"team2_id": "team_id"})[["game_id", "map", "started_at", "team_id"]],
    ]).sort_values("started_at")
    label_to_ability = {v: k for k, v in PLACEABLE.items()}
    cases = 0
    for (team_id, map_name), hist in long.groupby(["team_id", "map"]):
        hist = hist.drop_duplicates("game_id")
        if len(hist) <= MIN_TRAIN_MAPS:
            continue
        for i in range(MIN_TRAIN_MAPS, len(hist)):
            train_ids = set(hist["game_id"].iloc[:i])
            test_id = hist["game_id"].iloc[i]
            for side in ("defender", "attacker"):
                spots = utility_spots(team_id, map_name, side, games_ids=train_ids, min_rate=0.2)
                if not spots:
                    continue
                test_rounds = team_rounds(team_id, map_name, side)
                test_rounds = test_rounds[test_rounds["game_id"] == test_id]
                team_casts = casts[(casts["team_id"] == team_id) & (casts["game_id"] == test_id) & (casts["side"] == side)]
                # baseline: all other teams on this map and side
                col = "def_team_id" if side == "defender" else "atk_team_id"
                other_rounds = rounds[(rounds["map"] == map_name) & (rounds[col] != team_id)]
                other_casts = casts[(casts["map"] == map_name) & (casts["side"] == side) & (casts["team_id"] != team_id)]
                for s in spots[:5]:
                    ability = label_to_ability[s.label]
                    rows.append({
                        "team_id": team_id, "map": map_name, "side": side, "spot": f"{s.label} @ {s.callout}",
                        "train_maps": i, "train_rounds": s.rounds_total, "predicted": s.rate, "forecast": s.expected,
                        "observed": _rate_near(team_casts, test_rounds, ability, s.x, s.y),
                        "baseline": _rate_near(other_casts, other_rounds, ability, s.x, s.y),
                        "test_rounds": len(test_rounds),
                    })
            cases += 1
            if max_cases and cases >= max_cases:
                return pd.DataFrame(rows)
    return pd.DataFrame(rows)


def summary(df: pd.DataFrame) -> str:
    if df.empty:
        return "No backtest results with at least five test rounds."
    df = df.dropna(subset=["observed"])
    df = df[df["test_rounds"] >= 5]
    if df.empty:
        return "No backtest results with at least five test rounds."
    mae = (df["predicted"] - df["observed"]).abs().mean()
    mae_base = (df["baseline"] - df["observed"]).abs().mean()
    mae_text = f"{mae:.1%}" if pd.notna(mae) else "unavailable"
    mae_base_text = f"{mae_base:.1%}" if pd.notna(mae_base) else "unavailable"
    corr = df[["predicted", "observed"]].corr().iloc[0, 1]
    strong = df[df["predicted"] >= 0.6]
    strong_summary = (
        f"spots used in >=60% of past rounds: {len(strong):,}; in the next map they appeared in "
        f"{(strong['observed'] > 0).mean():.0%} of cases, average {strong['observed'].mean():.0%} of rounds"
        if not strong.empty else "no spots met the 60% past-round threshold"
    )
    lines = [
        f"spots checked: {len(df):,} ({df['team_id'].nunique()} teams, {df['map'].nunique()} maps)",
        f"mean error, scouting from past maps: {mae_text}   vs   'average team' guess: {mae_base_text}",
        f"correlation predicted vs next map: {corr:.2f}" if pd.notna(corr) else "correlation predicted vs next map: unavailable",
        strong_summary,
    ]
    bins = pd.cut(df["predicted"], [0.2, 0.4, 0.6, 0.8, 1.0001], include_lowest=True)
    cal = df.groupby(bins, observed=True).agg(n=("observed", "size"), predicted=("predicted", "mean"), observed=("observed", "mean"))
    lines.append("calibration (predicted bucket -> observed next map):\n" + cal.round(2).to_string())
    return "\n".join(lines)


if __name__ == "__main__":
    result = run(int(sys.argv[1]) if len(sys.argv) > 1 else None)
    result.to_parquet(DERIVED / "backtest.parquet", index=False)
    print(summary(result))
