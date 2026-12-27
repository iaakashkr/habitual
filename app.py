"""C9 Scout: VALORANT utility and Operator tendencies for Cloud9 coaches.

Run:  uv run streamlit run app.py
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from c9scout.analysis import (
    PLACEABLE, TIME_WINDOWS, games, operator_profile, table, teams, utility_spots, wilson,
)
from c9scout.counters import counter_for, operator_counter
from c9scout.plots import points_figure, spots_figure

st.set_page_config(page_title="C9 Scout", page_icon="🎯", layout="wide")

CLOUD9 = {"79": "Cloud9", "3429": "Cloud9 GC"}


@st.cache_data
def team_options() -> pd.DataFrame:
    g = games()
    long = pd.concat([
        g[["game_id", "map", "started_at", "team1_id", "team1_name"]].set_axis(["game_id", "map", "started_at", "team_id", "name"], axis=1),
        g[["game_id", "map", "started_at", "team2_id", "team2_name"]].set_axis(["game_id", "map", "started_at", "team_id", "name"], axis=1),
    ])
    return long


@st.cache_data
def cloud9_opponents(c9_id: str) -> list[str]:
    g = games().sort_values("started_at", ascending=False)
    rows = g[(g["team1_id"] == c9_id) | (g["team2_id"] == c9_id)]
    opp = [r["team2_id"] if r["team1_id"] == c9_id else r["team1_id"] for _, r in rows.iterrows()]
    return list(dict.fromkeys(opp))


def team_name(team_id: str) -> str:
    t = teams().set_index("team_id")["name"]
    return CLOUD9.get(team_id) or t.get(team_id, team_id)


# ---------- sidebar ----------
st.sidebar.title("🎯 C9 Scout")
c9_id = st.sidebar.radio("Our roster", list(CLOUD9), format_func=CLOUD9.get, horizontal=True)
mode = st.sidebar.radio("Scout", ["Opponent", "Ourselves (self-scout)"])
long = team_options()
if mode == "Opponent":
    opp_ids = cloud9_opponents(c9_id)
    others = sorted(set(long["team_id"]) - set(opp_ids) - set(CLOUD9), key=team_name)
    team_id = st.sidebar.selectbox(
        "Opponent", opp_ids + others,
        format_func=lambda t: f"{team_name(t)}{'  (played us)' if t in opp_ids else ''}",
    )
else:
    team_id = c9_id
maps_played = long[long["team_id"] == team_id]["map"].value_counts()
map_name = st.sidebar.selectbox("Map", list(maps_played.index), format_func=lambda m: f"{m.title()} ({maps_played[m]} maps)")
side = st.sidebar.radio("Side", ["defender", "attacker"], format_func=str.title, horizontal=True)
st.sidebar.caption(
    "Data: official GRID esports data (VCT Americas, Masters, Game Changers, 2025-2026). "
    "Every number shows its sample size."
)

tname = team_name(team_id)
rounds = table("rounds")
col = "def_team_id" if side == "defender" else "atk_team_id"
team_r = rounds[(rounds[col] == team_id) & (rounds["map"] == map_name)]
n_maps = team_r["game_id"].nunique()
st.title(f"{tname} · {map_name.title()} · {side.title()}")
st.caption(f"Based on {len(team_r)} {side} rounds across {n_maps} maps. Last map in data: "
           f"{team_r['map_date'].max():%d %b %Y}" if len(team_r) else "No rounds in data.")
if n_maps < 3 and len(team_r):
    st.warning("Small sample: fewer than 3 maps. Treat patterns as hints, not habits.")

tab_report, tab_util, tab_op, tab_check = st.tabs(
    ["📋 Scouting report", "🧱 Utility placement", "🔭 Operator", "✅ Does it hold?"]
)

# ---------- scouting report ----------
with tab_report:
    spots = utility_spots(team_id, map_name, side, min_rate=0.3)
    op = operator_profile(team_id, map_name, side)
    left, right = st.columns([3, 2])
    with left:
        st.plotly_chart(spots_figure(map_name, spots[:6], show_points=False), use_container_width=True, key="chart1")
    with right:
        st.subheader("Key tendencies")
        if not spots and not op.op_rounds:
            st.info("No pattern repeats in 30%+ of rounds in this sample.")
        for s in spots[:5]:
            lo, hi = s.ci
            with st.container(border=True):
                st.markdown(f"**{s.label} · {s.callout}**")
                st.progress(min(1.0, s.rate), text=f"{s.rate:.0%} of rounds ({s.rounds_with}/{s.rounds_total}, likely {lo:.0%}-{hi:.0%})")
                st.caption(f"{s.players} · {s.games} maps · " + ("buy phase" if s.median_t < 0 else f"~{s.median_t:.0f}s in"))
                st.markdown(f"💡 {counter_for(s.label, s.callout)}")
        if op.op_rounds:
            with st.container(border=True):
                lo, hi = wilson(op.op_rounds, op.rounds_total)
                st.markdown(f"**Operator · {op.holders[0][0]}**")
                st.progress(min(1.0, op.buy_rate), text=f"Operator in {op.buy_rate:.0%} of rounds ({op.op_rounds}/{op.rounds_total}, likely {lo:.0%}-{hi:.0%})")
                if op.spots:
                    s = op.spots[0]
                    st.markdown(f"💡 {operator_counter(s.label, s.callout, s.rate)}")

# ---------- utility placement ----------
with tab_util:
    c1, c2, c3 = st.columns([2, 2, 1])
    window_name = c1.selectbox("When", ["any time", *TIME_WINDOWS])
    present = sorted(set(table("casts").query("team_id == @team_id and map == @map_name and side == @side")["ability"]) & set(PLACEABLE))
    chosen = c2.multiselect("Utility", present, default=present, format_func=PLACEABLE.get)
    min_pct = c3.slider("Min. % of rounds", 10, 90, 20, 5)
    min_rate = min_pct / 100
    window = TIME_WINDOWS.get(window_name)
    spots_u = utility_spots(team_id, map_name, side, set(chosen) or None, window, min_rate=min_rate)
    st.plotly_chart(spots_figure(map_name, spots_u[:8]), use_container_width=True, key="chart2")
    if spots_u:
        st.dataframe(pd.DataFrame([{
            "Utility": s.label, "Where": s.callout, "Rounds": f"{s.rounds_with}/{s.rounds_total}",
            "Rate": f"{s.rate:.0%}", "Likely range": f"{s.ci[0]:.0%}-{s.ci[1]:.0%}", "Maps": s.games,
            "Players": s.players, "When": "buy phase" if s.median_t < 0 else f"~{s.median_t:.0f}s",
        } for s in spots_u]), hide_index=True, use_container_width=True, key="chart3")
        st.caption("Positions are where the player stood when using the ability. For placed utility "
                   "(trapwires, alarmbots, sensors) that is within a few metres of where it sits.")

# ---------- operator ----------
with tab_op:
    w_name = st.radio("Round time", ["0-20s", "20-40s", "40s+"], horizontal=True)
    op_w = operator_profile(team_id, map_name, side, window=TIME_WINDOWS[w_name])
    a, b, c = st.columns(3)
    a.metric("Operator rounds", f"{op_w.op_rounds}/{op_w.rounds_total}", f"{op_w.buy_rate:.0%} of non-pistol rounds", delta_color="off")
    b.metric("Main holder", op_w.holders[0][0] if op_w.holders else "-",
             f"{op_w.holders[0][1] / op_w.op_rounds:.0%} of Operator rounds" if op_w.holders else "", delta_color="off")
    c.metric("Operator kills", len(op_w.kills),
             f"median {op_w.kills['t'].median():.0f}s into the round" if len(op_w.kills) else "", delta_color="off")
    l2, r2 = st.columns(2)
    with l2:
        st.markdown(f"**Where the Operator player stands, {w_name}**")
        st.plotly_chart(spots_figure(map_name, op_w.spots[:5], height=480), use_container_width=True, key="chart4")
        for s in op_w.spots[:3]:
            st.markdown(f"- {s.label} at **{s.callout}**: {s.rate:.0%} of Operator rounds ({s.rounds_with}/{s.rounds_total})")
    with r2:
        st.markdown("**Where their Operator kills come from**")
        st.plotly_chart(points_figure(map_name, op_w.kills[["kx", "ky"]].dropna().to_numpy(), name="Operator kill", height=480),
                        use_container_width=True, key="chart5")
        if len(op_w.kills):
            bins = pd.cut(op_w.kills["t"], [0, 20, 40, 150], labels=["0-20s", "20-40s", "40s+"])
            st.bar_chart(bins.value_counts().sort_index())

# ---------- backtest ----------
with tab_check:
    st.subheader("Do these patterns actually repeat?")
    st.write("For every team and map, we learned spots from **earlier maps only** and checked them on the "
             "**next** map that team played. If scouting works, spots that were used often before should be "
             "used often again.")
    try:
        bt = pd.read_parquet("derived/backtest.parquet").dropna(subset=["observed"])
        bt = bt[bt["test_rounds"] >= 5]
    except FileNotFoundError:
        bt = pd.DataFrame()
    if bt.empty:
        st.info("Run `uv run python -m c9scout.backtest` to build the check.")
    else:
        bins = pd.cut(bt["predicted"], [0.2, 0.4, 0.6, 0.8, 1.0001], labels=["20-40%", "40-60%", "60-80%", "80-100%"], include_lowest=True)
        cal = bt.groupby(bins, observed=True).agg(spots=("observed", "size"), predicted=("predicted", "mean"), next_map=("observed", "mean"))
        m1, m2, m3 = st.columns(3)
        strong = bt[bt["predicted"] >= 0.6]
        m1.metric("Spots checked", f"{len(bt):,}", f"{bt['team_id'].nunique()} teams", delta_color="off")
        m2.metric("Strong habits that showed up again", f"{(strong['observed'] > 0).mean():.0%}", f"{len(strong):,} spots used in 60%+ of past rounds", delta_color="off")
        m3.metric("Average error", f"{(bt['predicted'] - bt['observed']).abs().mean():.0%}",
                  f"vs {(bt['baseline'] - bt['observed']).abs().mean():.0%} guessing from the average team", delta_color="off")
        st.dataframe(cal.style.format({"predicted": "{:.0%}", "next_map": "{:.0%}"}), use_container_width=True, key="chart6")
        mine = bt[(bt["team_id"] == team_id) & (bt["map"] == map_name) & (bt["side"] == side)]
        if len(mine):
            st.markdown(f"**{tname} on {map_name.title()} ({side})**: track record of past predictions")
            st.dataframe(mine[["spot", "train_maps", "predicted", "observed"]].rename(columns={"observed": "next map"})
                         .style.format({"predicted": "{:.0%}", "next map": "{:.0%}"}), hide_index=True, use_container_width=True, key="chart7")

st.caption("VALORANT is a trademark of Riot Games, Inc. C9 Scout isn't endorsed by Riot Games. Minimaps via valorant-api.com.")
