"""Operator profiles for Cloud9 and its most frequent opponents (aggregates only)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from c9scout.analysis import games, operator_profile, teams  # noqa: E402

g = games()
t = teams().set_index("team_id")["name"]
c9 = "79"
c9g = g[(g["team1_id"] == c9) | (g["team2_id"] == c9)]
opps = [(r["team2_id"] if r["team1_id"] == c9 else r["team1_id"]) for _, r in c9g.iterrows()]
for team_id in [c9] + list(dict.fromkeys(opps))[:4]:
    tg = g[(g["team1_id"] == team_id) | (g["team2_id"] == team_id)]
    for m in tg["map"].value_counts().index[:2]:
        for side in ("defender", "attacker"):
            p = operator_profile(team_id, m, side)
            if p.op_rounds >= 8:
                print(f"\n## {t.get(team_id, team_id)} | {m} | {side}")
                for s in p.sentences(t.get(team_id, team_id)):
                    print(" -", s)
                print("   Operator kills:", len(p.kills), "| median time:", round(p.kills["t"].median(), 1) if len(p.kills) else "-")
