"""Small samples overstate habits. Pull each team's rate toward the league rate at that spot,
weighted by how many rounds we have (empirical-Bayes style), and pick the weight on the backtest."""

from pathlib import Path

import pandas as pd

bt = pd.read_parquet(Path(__file__).resolve().parents[1] / "derived" / "backtest.parquet").dropna(subset=["observed"])
bt = bt[bt["test_rounds"] >= 5]
print(f"rows {len(bt):,}")


def shrink(df: pd.DataFrame, a: float, b: float) -> pd.Series:
    k = df["predicted"] * df["train_rounds"]
    return (k + a * df["baseline"]) / (df["train_rounds"] + a) * b + (1 - b) * df["baseline"]


rows = []
for a in [0, 5, 10, 20, 40, 80]:
    for b in [1.0, 0.9, 0.8, 0.7]:
        p = shrink(bt, a, b)
        rows.append({"a": a, "b": b, "mae": (p - bt["observed"]).abs().mean(), "brier": ((p - bt["observed"]) ** 2).mean()})
res = pd.DataFrame(rows).sort_values("brier")
print(res.head(8).round(4).to_string(index=False))
print("raw   :", round((bt["predicted"] - bt["observed"]).abs().mean(), 4), "brier", round(((bt["predicted"] - bt["observed"]) ** 2).mean(), 4))
print("league:", round((bt["baseline"] - bt["observed"]).abs().mean(), 4), "brier", round(((bt["baseline"] - bt["observed"]) ** 2).mean(), 4))
best = res.iloc[0]
p = shrink(bt, best["a"], best["b"])
bins = pd.cut(p, [0, 0.2, 0.4, 0.6, 0.8, 1.0001], include_lowest=True)
print(bt.assign(p=p).groupby(bins, observed=True).agg(n=("observed", "size"), predicted=("p", "mean"), observed=("observed", "mean")).round(2))
strong = bt[p >= 0.6]
print("strong after shrink:", len(strong), "seen again:", round((strong["observed"] > 0).mean(), 3), "avg obs:", round(strong["observed"].mean(), 3))

# Out-of-sample check: tune on half the teams, score on the other half (and swap).
teams = sorted(bt["team_id"].unique())
halves = [set(teams[::2]), set(teams[1::2])]
for fit, test in [(halves[0], halves[1]), (halves[1], halves[0])]:
    f, t = bt[bt["team_id"].isin(fit)], bt[bt["team_id"].isin(test)]
    grid = [(a, b) for a in [0, 5, 10, 20, 40] for b in [1.0, 0.9, 0.8, 0.7, 0.6]]
    a, b = min(grid, key=lambda ab: ((shrink(f, *ab) - f["observed"]) ** 2).mean())
    print(f"fit on {len(fit)} teams -> a={a}, b={b}; held-out brier {((shrink(t, a, b) - t['observed']) ** 2).mean():.4f} "
          f"vs raw {((t['predicted'] - t['observed']) ** 2).mean():.4f} vs league {((t['baseline'] - t['observed']) ** 2).mean():.4f}")
