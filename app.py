"""Habitual: VALORANT utility and Operator habits for Cloud9 coaches.

Run:  uv run streamlit run app.py
"""

from __future__ import annotations

from html import escape

import pandas as pd
import streamlit as st
from streamlit.delta_generator import DeltaGenerator

from c9scout.analysis import (
    ECONOMY_TYPES,
    PLACEABLE,
    TIME_WINDOWS,
    Spot,
    forecast,
    games,
    operator_profile,
    table,
    team_rounds,
    teams,
    utility_spots,
    wilson,
)
from c9scout.brief import brief_html, brief_markdown
from c9scout.counters import counter_for, operator_counter
from c9scout.plots import points_figure, spots_figure
from c9scout.theme import CSS

st.set_page_config(page_title="Habitual", page_icon="assets/favicon.png", layout="wide", initial_sidebar_state="collapsed")
st.markdown(CSS, unsafe_allow_html=True)

CLOUD9 = {"79": "Cloud9", "3429": "Cloud9 GC"}
SIDE_LABEL = {"defender": "Defense", "attacker": "Attack"}
ECONOMY_LABEL = {None: "All rounds", "pistol": "Pistol rounds", "eco": "Eco rounds", "force": "Force buys", "full": "Full buys"}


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
    return list(dict.fromkeys(r["team2_id"] if r["team1_id"] == c9_id else r["team1_id"] for _, r in rows.iterrows()))


def team_name(team_id: str) -> str:
    return CLOUD9.get(team_id) or teams().set_index("team_id")["name"].get(team_id, team_id)


def when(t: float) -> str:
    return "buy phase" if t < 0 else f"~{t:.0f}s into the round"


def html(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


def section(title: str) -> None:
    html(f'<div class="section">{escape(title)}</div>')


def tendency(what: str, where: str, rate: float, nxt: float | None, detail: str, counter: str, kind: str = "") -> None:
    nxt_html = f"<small>next map {nxt:.0%}</small>" if nxt is not None else "<small>of rounds</small>"
    html(f"""<div class="row {kind}">
        <div><div class="what">{escape(what)}</div><div class="where">{escape(where)}</div></div>
        <div class="num">{rate:.0%}{nxt_html}</div>
        <div class="detail">{escape(detail)}</div>
        <div class="counter"><span>Counter</span>{escape(counter)}</div></div>""")


def stat(col: DeltaGenerator, label: str, value: str, detail: str = "") -> None:
    col.markdown(f'<div class="stat"><div class="k">{escape(label)}</div><div class="v">{escape(value)}</div>'
                 f'<div class="d">{escape(detail)}</div></div>', unsafe_allow_html=True)


def table_html(rows: list[dict], numeric: set[str] = frozenset()) -> None:
    if not rows:
        return
    cols = list(rows[0])
    head = "".join(f'<th class="{"n" if c in numeric else ""}">{escape(c)}</th>' for c in cols)
    body = "".join(
        "<tr>" + "".join(f'<td class="{"n" if c in numeric else ""}">{escape(str(r[c]))}</td>' for c in cols) + "</tr>"
        for r in rows
    )
    html(f'<table class="t"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>')


def evidence(s: Spot) -> str:
    lo, hi = s.ci
    return f"{s.rounds_with} of {s.rounds_total} rounds · {s.games} maps · range {lo:.0%}–{hi:.0%} · {s.players} · {when(s.median_t)}"


# ---------- top bar + filters ----------
html('<div class="topbar"><div class="brand">Habit<b>ual</b></div>'
     '<div class="crumbs">VALORANT pre-match scouting · official GRID data</div></div>')
apps = appearances()
f1, f2, f3, f4, f5, f6 = st.columns([1.0, 1.1, 2.0, 1.5, 1.0, 1.2], gap="medium")
c9_id = f1.selectbox("Roster", list(CLOUD9), format_func=CLOUD9.get)
mode = f2.selectbox("Scouting", ["Opponent", "Self-scout"])
if mode == "Opponent":
    opp_ids = cloud9_opponents(c9_id)
    others = sorted(set(apps["team_id"]) - set(opp_ids) - set(CLOUD9), key=team_name)
    team_id = f3.selectbox("Team", opp_ids + others,
                           format_func=lambda t: f"{team_name(t)}  ·  played us" if t in opp_ids else team_name(t))
else:
    team_id = c9_id
    f3.selectbox("Team", [c9_id], format_func=team_name, disabled=True)
maps_played = apps[apps["team_id"] == team_id]["map"].value_counts()
map_name = f4.selectbox("Map", list(maps_played.index), format_func=lambda m: f"{m.title()}  ·  {maps_played[m]} maps")
side = f5.selectbox("Side", ["defender", "attacker"], format_func=SIDE_LABEL.get)
rounds_by_economy = {e: team_rounds(team_id, map_name, side, e) for e in [None, *ECONOMY_TYPES]}
economy = f6.selectbox("Round type", [None, *ECONOMY_TYPES],
                       format_func=lambda e: f"{ECONOMY_LABEL[e]}  ·  {len(rounds_by_economy[e])} rounds")
scope = ECONOMY_LABEL[economy]

tname = team_name(team_id)
team_r = rounds_by_economy[economy]
n_maps = team_r["game_id"].nunique()
latest = f"{team_r['map_date'].max():%d %b %Y}" if len(team_r) else "—"

html(f'<div class="herowrap"><div><div class="eyebrow">{"Self-scout" if mode == "Self-scout" else "Opponent report"}</div>'
     f'<div class="hero">{escape(tname)}</div>'
     f'<div class="hero-sub">{escape(map_name.title())} · {SIDE_LABEL[side]} · {scope}</div></div>'
     f'<div class="facts"><div class="fact"><div class="k">Rounds</div><div class="v">{len(team_r)}</div></div>'
     f'<div class="fact"><div class="k">Maps</div><div class="v">{n_maps}</div></div>'
     f'<div class="fact"><div class="k">Latest map</div><div class="v">{latest}</div></div></div></div>')
if 0 < n_maps < 3:
    st.warning("Fewer than 3 maps in the data. Read these as hints rather than habits.")
if team_r.empty:
    st.info(f"No rounds of type {scope.lower()} for this team on this map and side.")

tab_report, tab_util, tab_op, tab_check, tab_about = st.tabs(["Report", "Utility", "Operator", "Track record", "About the data"])

# ---------- report ----------
with tab_report:
    spots = utility_spots(team_id, map_name, side, min_rate=0.3, economy=economy)
    op = operator_profile(team_id, map_name, side, economy=economy)
    left, right = st.columns([1.35, 1], gap="large")
    with left:
        st.plotly_chart(spots_figure(map_name, spots[:6], show_points=False), width="stretch", key="report_map")
    with right:
        section("Repeated setups")
        if not spots and not op.op_rounds:
            html('<p class="note">Nothing repeats in 30% or more of rounds in this sample.</p>')
        for s in spots[:4]:
            tendency(s.label, s.callout, s.rate, s.expected, evidence(s), counter_for(s.label, s.callout))
        if op.op_rounds:
            lo, hi = wilson(op.op_rounds, op.rounds_total)
            main = op.holders[0][0]
            where = f"Usually {op.spots[0].callout}" if op.spots else "No fixed spot"
            counter = operator_counter(main, op.spots[0].callout, op.spots[0].rate) if op.spots else "Clear the common angles before swinging."
            tendency(f"Operator · {main}", where, op.buy_rate, None,
                     f"{op.op_rounds} of {op.rounds_total} non-pistol rounds · range {lo:.0%}–{hi:.0%}", counter, "op")
        brief_args = (tname, map_name, SIDE_LABEL[side], scope, len(team_r), n_maps, spots[:6], op)
        slug = f"{tname}-{map_name}-{side}-{economy or 'all'}".lower().replace(" ", "-")
        d1, d2 = st.columns(2)
        d1.download_button("Download brief (print to PDF)", brief_html(*brief_args), f"brief-{slug}.html",
                           "text/html", width="stretch", key="brief_html")
        d2.download_button("Download brief (Markdown)", brief_markdown(*brief_args), f"brief-{slug}.md",
                           "text/markdown", width="stretch", key="brief_md")

# ---------- utility ----------
with tab_util:
    c1, c2, c3 = st.columns([1.2, 3, 0.8], gap="medium")
    window_name = c1.selectbox("Round time", ["Any time", *TIME_WINDOWS])
    casts = table("casts")
    present = sorted(set(casts[(casts["team_id"] == team_id) & (casts["map"] == map_name) & (casts["side"] == side)]["ability"]) & set(PLACEABLE))
    chosen = c2.multiselect("Utility", present, default=present, format_func=PLACEABLE.get)
    min_rate = c3.number_input("Min. % of rounds", 10, 90, 20, 5) / 100
    spots_u = utility_spots(team_id, map_name, side, set(chosen) or None, TIME_WINDOWS.get(window_name), min_rate=min_rate,
                            economy=economy)
    m, t = st.columns([1.35, 1], gap="large")
    with m:
        st.plotly_chart(spots_figure(map_name, spots_u[:8]), width="stretch", key="utility_map")
    with t:
        section("Spots")
        if spots_u:
            table_html([{
                "Utility": s.label, "Location": s.callout, "Rounds": f"{s.rounds_with}/{s.rounds_total}",
                "Rate": f"{s.rate:.0%}", "Next map": f"{s.expected:.0%}", "Range": f"{s.ci[0]:.0%}–{s.ci[1]:.0%}",
            } for s in spots_u], numeric={"Rounds", "Rate", "Next map", "Range"})
            html('<p class="note" style="margin-top:12px">Positions are where the player stood when using the ability. '
                 "For placed utility (trapwires, alarmbots, sensors) that is within a few metres of where it sits.</p>")
        else:
            html('<p class="note">No spot reaches this threshold.</p>')

# ---------- operator ----------
with tab_op:
    w_name = st.columns([1, 4])[0].selectbox("Round time", ["0-20s", "20-40s", "40s+"], key="op_window")
    op_w = operator_profile(team_id, map_name, side, window=TIME_WINDOWS[w_name], economy=economy)
    a, b, c = st.columns(3, gap="large")
    op_detail = f"{op_w.buy_rate:.0%} of non-pistol rounds" if op_w.rounds_total else "No non-pistol rounds in this sample."
    stat(a, "Rounds with an Operator", f"{op_w.op_rounds}/{op_w.rounds_total}", op_detail)
    stat(b, "Main holder", op_w.holders[0][0] if op_w.holders else "—",
         f"{op_w.holders[0][1] / op_w.op_rounds:.0%} of those rounds" if op_w.holders and op_w.op_rounds else "")
    stat(c, "Operator kills", str(len(op_w.kills)),
         f"median {op_w.kills['t'].median():.0f}s into the round" if len(op_w.kills) else "")
    l2, r2 = st.columns(2, gap="large")
    with l2:
        section(f"Where they hold · {w_name}")
        st.plotly_chart(spots_figure(map_name, op_w.spots[:5], height=500), width="stretch", key="op_spots")
    with r2:
        section("Where their Operator kills come from")
        st.plotly_chart(points_figure(map_name, op_w.kills[["kx", "ky"]].dropna().to_numpy(), name="Operator kill", height=500),
                        width="stretch", key="op_kills")
    if op_w.spots:
        table_html([{"Player": s.label, "Location": s.callout, "Operator rounds": f"{s.rounds_with}/{s.rounds_total}",
                     "Share": f"{s.rate:.0%}"} for s in op_w.spots[:5]], numeric={"Operator rounds", "Share"})

# ---------- track record ----------
with tab_check:
    section("Do these patterns repeat in the next match?")
    html('<p class="prose">For every team and map, spots were learned from earlier maps only and then checked on the '
         "next map that team played. If the scouting is right, a spot forecast at 80% should show up in about 80% "
         "of the next map's rounds.</p>")
    try:
        bt = pd.read_parquet("derived/backtest.parquet").dropna(subset=["observed"])
        bt = bt[bt["test_rounds"] >= 5]
    except FileNotFoundError:
        bt = pd.DataFrame()
    if bt.empty:
        html('<p class="note">Run <code>uv run python -m c9scout.backtest</code> to build the track record.</p>')
    else:
        bt["forecast"] = [forecast(round(p * n), n, b) for p, n, b in zip(bt["predicted"], bt["train_rounds"], bt["baseline"], strict=True)]
        brier = {k: ((bt[c] - bt["observed"]) ** 2).mean() for k, c in [("f", "forecast"), ("raw", "predicted"), ("lg", "baseline")]}
        strong = bt[bt["forecast"] >= 0.6]
        m1, m2, m3 = st.columns(3, gap="large")
        stat(m1, "Forecasts checked", f"{len(bt):,}", f"{bt['team_id'].nunique()} teams · {bt['map'].nunique()} maps")
        strong_rate = f"{(strong['observed'] > 0).mean():.0%}" if not strong.empty else "—"
        strong_detail = (f"{len(strong):,} forecasts of 60%+, seen in {strong['observed'].mean():.0%} of rounds on average"
                         if not strong.empty else "No forecasts of 60%+ in this sample.")
        stat(m2, "Strong habits seen again", strong_rate, strong_detail)
        if pd.notna(brier["lg"]) and brier["lg"] > 0:
            forecast_gain = f"{1 - brier['f'] / brier['lg']:.0%}" if pd.notna(brier["f"]) else "—"
            raw_gain = f"{1 - brier['raw'] / brier['lg']:.0%}" if pd.notna(brier["raw"]) else "—"
        else:
            forecast_gain = raw_gain = "—"
        stat(m3, "Less error than a league guess", forecast_gain, f"raw past rate alone: {raw_gain}")
        bins = pd.cut(bt["forecast"], [0, 0.2, 0.4, 0.6, 0.8, 1.0001], labels=["0–20%", "20–40%", "40–60%", "60–80%", "80–100%"], include_lowest=True)
        cal = bt.groupby(bins, observed=True).agg(n=("observed", "size"), f=("forecast", "mean"), o=("observed", "mean"), r=("predicted", "mean"))
        section("Calibration")
        table_html([{"Forecast": str(i), "Forecasts": f"{int(row.n):,}", "Average forecast": f"{row.f:.0%}",
                     "Seen next map": f"{row.o:.0%}", "Raw past rate": f"{row.r:.0%}"} for i, row in cal.iterrows()],
                   numeric={"Forecasts", "Average forecast", "Seen next map", "Raw past rate"})
        html('<p class="note" style="margin-top:12px">The raw past rate overstates habits (a spot used in 90% of past rounds '
             "showed up in about 72% of the next map's rounds), so each forecast is pulled toward the league rate at that "
             "spot, more strongly when the sample is small. The weights were checked out of sample: fitted on half the "
             "teams, they gave the same gain on the other half.</p>")
        mine = bt[(bt["team_id"] == team_id) & (bt["map"] == map_name) & (bt["side"] == side)]
        if len(mine):
            section(f"{tname} · past forecasts")
            table_html([{"Spot": r.spot, "Maps learned from": r.train_maps, "Forecast": f"{r.forecast:.0%}",
                         "Seen next map": f"{r.observed:.0%}"} for r in mine.itertuples()],
                       numeric={"Maps learned from", "Forecast", "Seen next map"})

# ---------- about the data ----------
with tab_about:
    section("What Habitual knows and doesn't")
    html('<div class="prose"><ul>'
         "<li><b>Positions are where the player stood when casting</b>, from the GRID ability supplement. "
         "For placed utility (trapwires, alarmbots, sensors, cameras) that is within a few metres of where it sits. "
         "Thrown, fired and line utility (Viper's wall, smokes aimed on the tactical map) is shown where it was "
         "cast from, not where it landed: GRID does not record landing points.</li>"
         "<li><b>Some maps are less precise.</b> VCT Americas 2025 tracks movement once per second instead of "
         "five times, so a marker there can be a few metres off.</li>"
         "<li><b>Round types are our own labels</b> from the team's total loadout when the buy phase ends: "
         "pistol (rounds 1 and 13), eco under 7,500, force under 19,000, otherwise full buy.</li>"
         "<li><b>Every rate shows its sample.</b> The range is a 95% Wilson interval; fewer than 3 maps shows a "
         "warning.</li>"
         "<li><b>Next-map forecasts</b> pull the team's rate toward the league rate at the same spot when the "
         "sample is small. See the Track record tab for how well that worked.</li>"
         "<li><b>Counters are suggestions</b> written as rules of thumb for each kind of utility, not proven "
         "effects.</li>"
         "<li><b>Data:</b> 857 official GRID series (VCT Americas, Masters, Game Changers, 2025–2026), processed "
         "on this machine. Minimaps and callouts come from valorant-api.com.</li>"
         "</ul></div>")
html('<div class="footer">VALORANT is a trademark of Riot Games, Inc. Habitual is not endorsed by Riot Games. '
     "Minimaps from valorant-api.com. Match data © GRID, licensed for the Sky's The Limit 2026 hackathon.</div>")
