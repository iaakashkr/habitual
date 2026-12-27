"""Sanity checks on derived tables: null rates and value counts (prints aggregates only)."""

from pathlib import Path

import pandas as pd

D = Path(__file__).resolve().parents[1] / "derived"

for name in ["rounds", "player_rounds", "kills", "casts", "op_positions"]:
    df = pd.read_parquet(D / f"{name}.parquet")
    nulls = {c: round(df[c].isna().mean(), 3) for c in df.columns if df[c].isna().any()}
    print(f"== {name}: {len(df):,} rows; null share: {nulls}")

r = pd.read_parquet(D / "rounds.parquet")
print("rounds per game:", r.groupby("game_id").size().describe().round(1).to_dict())
pr = pd.read_parquet(D / "player_rounds.parquet")
print("players per round:", pr.groupby(["game_id", "round"]).size().value_counts().head().to_dict())
print("primary weapons:", pr["primary"].value_counts().head(10).to_dict())
k = pd.read_parquet(D / "kills.parquet")
print("kill weapons:", k["weapon"].value_counts().head(10).to_dict())
print("kill t (s):", k["t"].describe().round(1).to_dict())
c = pd.read_parquet(D / "casts.parquet")
print("cast quality:", c["quality"].value_counts().to_dict(), "| low_rate share:", round(c["low_rate"].mean(), 3))
print("top abilities:", c["ability"].value_counts().head(12).to_dict())
print("cast t (s):", c["t"].describe().round(1).to_dict())
