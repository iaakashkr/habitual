"""Analysis checks on real derived data (skipped if the ETL hasn't been run)."""

from pathlib import Path

import pandas as pd
import pytest

from c9scout.analysis import TIME_WINDOWS, games, operator_profile, utility_spots, wilson
from c9scout.counters import counter_for
from c9scout.maps import all_maps

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(not (ROOT / "derived" / "rounds.parquet").exists(), reason="run the ETL first")


def test_wilson_bounds():
    assert wilson(0, 0) == (0.0, 0.0)
    lo, hi = wilson(8, 10)
    assert 0.4 < lo < 0.8 < hi < 1.0
    assert wilson(10, 10)[1] == 1.0


def test_forecast_sits_between_league_and_team_rate():
    from c9scout.analysis import forecast

    assert forecast(0, 0, 0.3) == 0.3
    f = forecast(18, 20, 0.2)
    assert 0.2 < f < 0.9
    assert forecast(180, 200, 0.2) > f  # more evidence -> closer to the team's own rate


def test_round_economy_labels():
    from c9scout.analysis import ECONOMY_TYPES, round_economy

    eco = round_economy()
    assert set(eco["economy"]) <= set(ECONOMY_TYPES)
    assert (eco.loc[eco["round"].isin({1, 13}), "economy"] == "pistol").all()
    assert not eco.duplicated(["game_id", "round", "team_id"]).any()


def test_economy_filter_splits_rounds():
    from c9scout.analysis import ECONOMY_TYPES, team_rounds

    team, map_name, side = _sample_cases(1)[0]
    total = len(team_rounds(team, map_name, side))
    parts = sum(len(team_rounds(team, map_name, side, e)) for e in ECONOMY_TYPES)
    assert 0 < parts <= total


def test_brief_contains_the_numbers():
    from c9scout.analysis import operator_profile, utility_spots
    from c9scout.brief import brief_html, brief_markdown

    team, map_name, side = _sample_cases(1)[0]
    spots = utility_spots(team, map_name, side, min_rate=0.2)[:3]
    op = operator_profile(team, map_name, side)
    md = brief_markdown("Team", map_name, side, "All rounds", 10, 2, spots, op)
    html = brief_html("Team", map_name, side, "All rounds", 10, 2, spots, op)
    for s in spots:
        assert f"{s.rounds_with}/{s.rounds_total}" in md
        assert s.callout in html
    assert html.startswith("<!doctype html>")


def test_every_map_in_data_has_minimap_coordinates():
    assert set(games()["map"].str.lower()) <= set(all_maps())


def _sample_cases(n: int = 12) -> list[tuple[str, str, str]]:
    g = games()
    long = pd.concat([g[["team1_id", "map"]].set_axis(["team", "map"], axis=1), g[["team2_id", "map"]].set_axis(["team", "map"], axis=1)])
    counts = long.value_counts().reset_index()
    picks = counts.iloc[:: max(1, len(counts) // n)].head(n)
    return [(r.team, r.map, side) for r in picks.itertuples() for side in ("defender", "attacker")]


@pytest.mark.parametrize("team,map_name,side", _sample_cases())
def test_spots_are_consistent(team, map_name, side):
    for window in [None, *TIME_WINDOWS.values()]:
        for s in utility_spots(team, map_name, side, window=window, min_rate=0.1):
            assert 0 < s.rounds_with <= s.rounds_total
            lo, hi = s.ci
            assert lo <= s.rate <= hi
            assert s.callout
            assert counter_for(s.label, s.callout)


@pytest.mark.parametrize("team,map_name,side", _sample_cases(6))
def test_operator_profile_is_consistent(team, map_name, side):
    p = operator_profile(team, map_name, side)
    assert 0 <= p.op_rounds <= p.rounds_total
    assert sum(n for _, n in p.holders) >= p.op_rounds
    for s in p.spots:
        assert s.rounds_with <= p.op_rounds
    assert p.sentences("Team")
