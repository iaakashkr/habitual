"""First look: Cloud9's recent opponents, their most repeated utility spots (prints aggregates only)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from c9scout.analysis import games, teams, utility_spots  # noqa: E402

g = games()
t = teams()
print("Cloud9 teams:", t[t["name"].str.contains("Cloud9")].to_dict("records"))
c9_ids = set(t[t["name"].str.contains("Cloud9")]["team_id"])
c9_games = g[g["team1_id"].isin(c9_ids) | g["team2_id"].isin(c9_ids)].sort_values("started_at")
opp = []
for _, r in c9_games.iterrows():
    o = (r["team2_id"], r["team2_name"]) if r["team1_id"] in c9_ids else (r["team1_id"], r["team1_name"])
    opp.append((*o, r["map"]))
seen = []
for oid, oname, m in reversed(opp):
    if (oid, m) not in [(a, b) for a, _, b in seen]:
        seen.append((oid, oname, m))
for oid, oname, m in seen[:8]:
    n_games = ((g["team1_id"] == oid) | (g["team2_id"] == oid)) & (g["map"] == m)
    print(f"\n### {oname} on {m} ({n_games.sum()} maps in data)")
    for side in ("defender", "attacker"):
        for s in utility_spots(oid, m, side, min_rate=0.3)[:3]:
            print(" -", s.sentence(oname), "| players:", s.players)
