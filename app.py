"""C9 Scout: VALORANT utility and Operator tendencies for Cloud9 coaches.

Run:  uv run streamlit run app.py
"""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from c9scout.analysis import (
    PLACEABLE,
    TIME_WINDOWS,
    Spot,
    forecast,
    games,
    operator_profile,
    table,
    teams,
    utility_spots,
    wilson,
)
from c9scout.counters import counter_for, operator_counter
from c9scout.plots import points_figure, spots_figure

st.set_page_config(page_title="C9 Scout", layout="wide", initial_sidebar_state="expanded")

CLOUD9 = {"79": "Cloud9", "3429": "Cloud9 GC"}
SIDE_LABEL = {"defender": "Defense", "attacker": "Attack"}

st.markdown(
    """
    <style>
      #MainMenu, footer, header [data-testid="stToolbar"] {visibility: hidden;}
      .block-container {padding-top: 1.6rem; max-width: 1500px;}
      h1 {font-size: 1.7rem !important; font-weight: 650 !important; letter-spacing: -0.01em;}
      .sub {color: #8a99a8; font-size: 0.92rem; margin-top: -0.6rem; margin-bottom: 1rem;}
      .wordmark {font-weight: 700; font-size: 1.15rem; letter-spacing: 0.08em;}
      .wordmark span {color: #00AEEF;}
      .card {border: 1px solid #22303d; border-radius: 6px; padding: 12px 14px; margin-bottom: 10px; background: #111a23;}
      .card .row {display: flex; justify-content: space-between; align-items: baseline;}
      .card .what {font-weight: 600; font-size: 0.98rem;}
      .card .where {color: #8a99a8; font-size: 0.88rem;}
      .card .pct {font-size: 1.5rem; font-weight: 700; color: #00AEEF; font-variant-numeric: tabular-nums;}
      .bar {height: 4px; background: #22303d; border-radius: 2px; margin: 8px 0 6px;}
      .bar > div {height: 4px; background: #00AEEF; border-radius: 2px;}
      .evidence {color: #8a99a8; font-size: 0.82rem;}
      .counter {font-size: 0.86rem; margin-top: 6px; color: #c9d4de;}
      .counter b {color: #E8EDF2;}
      .note {color: #8a99a8; font-size: 0.8rem;}
      .stat {border-left: 2px solid #00AEEF; padding: 2px 0 2px 12px; margin-bottom: 12px;}
      .stat .k {color: #8a99a8; font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.05em;}
      .stat .v {font-size: 1.6rem; font-weight: 650; font-variant-numeric: tabular-nums;}
      .stat .d {color: #8a99a8; font-size: 0.82rem;}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def appearances() -> pd.DataFrame:
    g = games()
    cols = ["game_id", "map", "started_at", "team_id", "name"]
    return pd.concat([
        g[["game_id", "map", "started_at", "team1_id", "team1_name"]].set_axis(cols, axis=1),
        g[["game_id", "map", "started_at", "team2_id", "team2_name"]].set_axis(cols, axis=1),
    ])


@st.cache_data
def cloud9_opponents(c9_id: str) -> list[str]:
    g = games().sort_values("started_at", ascending=False)
    rows = g[(g["team1_id"] == c9_id) | (g["team2_id"] == c9_id)]
    opp = [r["team2_id"] if r["team1_id"] == c9_id else r["team1_id"] for _, r in rows.iterrows()]
    return list(dict.fromkeys(opp))


def team_name(team_id: str) -> str:
    return CLOUD9.get(team_id) or teams().set_index("team_id")["name"].get(team_id, team_id)


def when(t: float) -> str:
    return "buy phase" if t < 0 else f"~{t:.0f}s into the round"


def card(title: str, where: str, rate: float, evidence: str, counter: str, expected: float | None = None) -> None:
    forecast_html = f'<div class="evidence">Forecast for their next map: <b>{expected:.0%}</b></div>' if expected is not None else ""
    st.markdown(
        f"""<div class="card">
              <div class="row"><div><div class="what">{html.escape(title)}</div>
              <div class="where">{html.escape(where)}</div></div>
              <div class="pct">{rate:.0%}</div></div>
              <div class="bar"><div style="width:{min(rate, 1) * 100:.0f}%"></div></div>
              <div class="evidence">{html.escape(evidence)}</div>
              {forecast_html}
              <div class="counter"><b>Counter:</b> {html.escape(counter)}</div>
            </div>""",
        unsafe_allow_html=True,
    )


def stat(col, label: str, value: str, detail: str = "") -> None:
    col.markdown(
        f'<div class="stat"><div class="k">{html.escape(label)}</div><div class="v">{html.escape(value)}</div>'
        f'<div class="d">{html.escape(detail)}</div></div>',
        unsafe_allow_html=True,
    )


def spot_evidence(s: Spot) -> str:
    lo, hi = s.ci
    return f"{s.rounds_with}/{s.rounds_total} rounds · {s.games} maps · range {lo:.0%}–{hi:.0%} · {s.players} · {when(s.median_t)}"


# ---------- sidebar ----------
st.sidebar.markdown('<div class="wordmark">C9 <span>SCOUT</span></div>', unsafe_allow_html=True)
st.sidebar.caption("VALORANT pre-match scouting")
c9_id = st.sidebar.radio("Our roster", list(CLOUD9), format_func=CLOUD9.get, horizontal=True)
mode = st.sidebar.radio("Scout", ["Opponent", "Ourselves (self-scout)"])
apps = appearances()
if mode == "Opponent":
    opp_ids = cloud9_opponents(c9_id)
    others = sorted(set(apps["team_id"]) - set(opp_ids) - set(CLOUD9), key=team_name)
    team_id = st.sidebar.selectbox(
        "Opponent", opp_ids + others,
        format_func=lambda t: f"{team_name(t)} · played us" if t in opp_ids else team_name(t),
    )
else:
    team_id = c9_id
maps_played = apps[apps["team_id"] == team_id]["map"].value_counts()
map_name = st.sidebar.selectbox("Map", list(maps_played.index), format_func=lambda m: f"{m.title()} ({maps_played[m]} maps)")
side = st.sidebar.radio("Side", ["defender", "attacker"], format_func=SIDE_LABEL.get, horizontal=True)
st.sidebar.markdown(
    '<p class="note">Official GRID esports data: VCT Americas, Masters and Game Changers, 2025–2026. '
    "Every number shows how many rounds it is based on.</p>",
    unsafe_allow_html=True,
)

tname = team_name(team_id)
rounds = table("rounds")
side_col = "def_team_id" if side == "defender" else "atk_team_id"
team_r = rounds[(rounds[side_col] == team_id) & (rounds["map"] == map_name)]
n_maps = team_r["game_id"].nunique()
st.title(f"{tname} — {map_name.title()}, {SIDE_LABEL[side].lower()}")
if len(team_r):
    st.markdown(
        f'<div class="sub">{len(team_r)} {SIDE_LABEL[side].lower()} rounds across {n_maps} maps · '
        f"latest {team_r['map_date'].max():%d %b %Y}</div>",
        unsafe_allow_html=True,
    )
else:
    st.markdown('<div class="sub">No rounds in the data for this selection.</div>', unsafe_allow_html=True)
if 0 < n_maps < 3:
    st.warning("Fewer than 3 maps in the data. Treat these as hints rather than habits.")

tab_report, tab_util, tab_op, tab_check = st.tabs(["Report", "Utility", "Operator", "Track record"])

# ---------- report ----------
with tab_report:
    spots = utility_spots(team_id, map_name, side, min_rate=0.3)
    op = operator_profile(team_id, map_name, side)
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.plotly_chart(spots_figure(map_name, spots[:6], show_points=False), use_container_width=True, key="report_map")
    with right:
        st.subheader("Repeated setups")
        if not spots and not op.op_rounds:
            st.info("Nothing repeats in 30% or more of rounds in this sample.")
        for s in spots[:5]:
            card(s.label, s.callout, s.rate, spot_evidence(s), counter_for(s.label, s.callout), s.expected)
        if op.op_rounds:
            lo, hi = wilson(op.op_rounds, op.rounds_total)
            main = op.holders[0][0]
            where = f"{op.spots[0].callout}, {op.spots[0].rate:.0%} of their Operator rounds" if op.spots else "no fixed spot"
            counter = operator_counter(main, op.spots[0].callout, op.spots[0].rate) if op.spots else "Clear common angles before swinging."
            card(f"Operator · {main}", where, op.buy_rate,
                 f"{op.op_rounds}/{op.rounds_total} non-pistol rounds · range {lo:.0%}–{hi:.0%}", counter)

# ---------- utility ----------
with tab_util:
    c1, c2, c3 = st.columns([2, 3, 1])
    window_name = c1.selectbox("Round time", ["Any time", *TIME_WINDOWS])
    casts = table("casts")
    present = sorted(set(casts[(casts["team_id"] == team_id) & (casts["map"] == map_name) & (casts["side"] == side)]["ability"]) & set(PLACEABLE))
    chosen = c2.multiselect("Utility", present, default=present, format_func=PLACEABLE.get)
    min_rate = c3.number_input("Min. % of rounds", 10, 90, 20, 5) / 100
    spots_u = utility_spots(team_id, map_name, side, set(chosen) or None, TIME_WINDOWS.get(window_name), min_rate=min_rate)
    st.plotly_chart(spots_figure(map_name, spots_u[:8]), use_container_width=True, key="utility_map")
    if spots_u:
        st.dataframe(pd.DataFrame([{
            "Utility": s.label, "Location": s.callout, "Rounds": f"{s.rounds_with}/{s.rounds_total}",
            "Rate": f"{s.rate:.0%}", "Next-map forecast": f"{s.expected:.0%}", "League": f"{s.league:.0%}", "Range": f"{s.ci[0]:.0%}–{s.ci[1]:.0%}", "Maps": s.games,
            "Players": s.players, "When": when(s.median_t),
        } for s in spots_u]), hide_index=True, use_container_width=True, key="utility_table")
    else:
        st.info("No spot reaches this threshold.")
    st.markdown('<p class="note">Positions are where the player stood when using the ability. For placed '
                "utility (trapwires, alarmbots, sensors) that is within a few metres of where it sits.</p>",
                unsafe_allow_html=True)

# ---------- operator ----------
with tab_op:
    w_name = st.radio("Round time", ["0-20s", "20-40s", "40s+"], horizontal=True)
    op_w = operator_profile(team_id, map_name, side, window=TIME_WINDOWS[w_name])
    a, b, c = st.columns(3)
    stat(a, "Rounds with an Operator", f"{op_w.op_rounds}/{op_w.rounds_total}", f"{op_w.buy_rate:.0%} of non-pistol rounds")
    stat(b, "Main holder", op_w.holders[0][0] if op_w.holders else "—",
         f"{op_w.holders[0][1] / op_w.op_rounds:.0%} of those rounds" if op_w.holders else "")
    stat(c, "Operator kills", str(len(op_w.kills)),
         f"median {op_w.kills['t'].median():.0f}s into the round" if len(op_w.kills) else "")
    l2, r2 = st.columns(2, gap="large")
    with l2:
        st.markdown(f"**Where the Operator player stands ({w_name})**")
        st.plotly_chart(spots_figure(map_name, op_w.spots[:5], height=480), use_container_width=True, key="op_spots")
        for s in op_w.spots[:3]:
            st.markdown(f"{s.label} at **{s.callout}** in {s.rate:.0%} of Operator rounds ({s.rounds_with}/{s.rounds_total})")
    with r2:
        st.markdown("**Where their Operator kills come from**")
        st.plotly_chart(points_figure(map_name, op_w.kills[["kx", "ky"]].dropna().to_numpy(), name="Operator kill", height=480),
                        use_container_width=True, key="op_kills")
        if len(op_w.kills):
            bins = pd.cut(op_w.kills["t"], [0, 20, 40, 150], labels=["0-20s", "20-40s", "40s+"])
            st.bar_chart(bins.value_counts().sort_index(), color="#00AEEF", height=180)

# ---------- track record ----------
with tab_check:
    st.subheader("Do these patterns repeat in the next match?")
    st.markdown(
        "For every team and map, spots were learned from earlier maps only and then checked on the next map "
        "that team played. If the scouting is right, a spot used in 80% of past rounds should show up in about "
        "80% of the next map's rounds."
    )
    try:
        bt = pd.read_parquet("derived/backtest.parquet").dropna(subset=["observed"])
        bt = bt[bt["test_rounds"] >= 5]
    except FileNotFoundError:
        bt = pd.DataFrame()
    if bt.empty:
        st.info("Run `uv run python -m c9scout.backtest` to build the track record.")
    else:
        bt["forecast"] = [forecast(round(p * n), n, b) for p, n, b in zip(bt["predicted"], bt["train_rounds"], bt["baseline"])]
        brier = {name: ((bt[col] - bt["observed"]) ** 2).mean() for name, col in
                 [("forecast", "forecast"), ("raw", "predicted"), ("league", "baseline")]}
        strong = bt[bt["forecast"] >= 0.6]
        m1, m2, m3 = st.columns(3)
        stat(m1, "Forecasts checked", f"{len(bt):,}", f"{bt['team_id'].nunique()} teams, {bt['map'].nunique()} maps")
        stat(m2, "Strong habits seen again", f"{(strong['observed'] > 0).mean():.0%}",
             f"{len(strong):,} forecasts of 60%+, seen in {strong['observed'].mean():.0%} of rounds on average")
        stat(m3, "Error vs league guess", f"{1 - brier['forecast'] / brier['league']:.0%} lower",
             f"raw past rate alone: {1 - brier['raw'] / brier['league']:.0%} lower")
        bins = pd.cut(bt["forecast"], [0, 0.2, 0.4, 0.6, 0.8, 1.0001], labels=["0–20%", "20–40%", "40–60%", "60–80%", "80–100%"], include_lowest=True)
        cal = bt.groupby(bins, observed=True).agg(Forecasts=("observed", "size"), Forecast=("forecast", "mean"),
                                                   **{"Seen next map": ("observed", "mean"), "Raw past rate": ("predicted", "mean")})
        cal.index.name = "Forecast"
        st.dataframe(cal.style.format({"Forecast": "{:.0%}", "Seen next map": "{:.0%}", "Raw past rate": "{:.0%}"}),
                     use_container_width=True, key="calibration")
        st.markdown(
            '<p class="note">The raw past rate overstates habits (a spot used in 90% of past rounds showed up in '
            "about 72% of the next map's rounds), so each forecast is pulled toward the league rate at that spot, "
            "more strongly when the sample is small. The weights were checked out of sample: fitted on half the "
            "teams, they gave the same gain on the other half.</p>",
            unsafe_allow_html=True,
        )
        mine = bt[(bt["team_id"] == team_id) & (bt["map"] == map_name) & (bt["side"] == side)]
        if len(mine):
            st.markdown(f"**{tname} on {map_name.title()}, {SIDE_LABEL[side].lower()}: past forecasts**")
            st.dataframe(mine[["spot", "train_maps", "forecast", "observed"]]
                         .rename(columns={"spot": "Spot", "train_maps": "Maps learned from", "forecast": "Forecast", "observed": "Seen next map"})
                         .style.format({"Forecast": "{:.0%}", "Seen next map": "{:.0%}"}),
                         hide_index=True, use_container_width=True, key="team_record")

st.markdown('<p class="note">VALORANT is a trademark of Riot Games, Inc. C9 Scout is not endorsed by Riot Games. '
            "Minimaps from valorant-api.com.</p>", unsafe_allow_html=True)
