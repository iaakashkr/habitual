"""Which ability ids belong to which agent, and when in the round they are used (aggregates only)."""

from pathlib import Path

import pandas as pd

D = Path(__file__).resolve().parents[1] / "derived"
c = pd.read_parquet(D / "casts.parquet", columns=["agent", "ability", "slot", "t"])
g = c.groupby(["agent", "ability", "slot"]).agg(n=("t", "size"), pre=("t", lambda s: (s < 0).mean()), med_t=("t", "median"))
g = g[g["n"] > 500].reset_index().sort_values(["agent", "slot"])
pd.set_option("display.width", 200, "display.max_rows", 200)
print(g.round(2).to_string(index=False))
