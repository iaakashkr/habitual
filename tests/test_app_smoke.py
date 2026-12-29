"""Smoke test: the app renders for both rosters, opponent and self-scout, both sides (needs derived/)."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"
pytestmark = pytest.mark.skipif(not (APP.parent / "derived" / "rounds.parquet").exists(), reason="run the ETL first")


def _run(**choices) -> AppTest:
    at = AppTest.from_file(str(APP), default_timeout=600)
    at.run()
    for label, value in choices.items():
        widget = next(w for w in [*at.selectbox, *at.radio] if w.label == label)
        widget.set_value(value)
        at.run()
    return at


def test_default_view_renders():
    at = _run()
    assert not at.exception, at.exception


def test_self_scout_attack_renders():
    at = _run(**{"Scouting": "Self-scout", "Side": "attacker"})
    assert not at.exception, at.exception
    assert any("Cloud9" in m.value for m in at.markdown)


def test_game_changers_roster_renders():
    at = _run(**{"Roster": "3429"})
    assert not at.exception, at.exception


def test_round_type_filter_renders():
    for economy in ["pistol", "eco", "force", "full"]:
        at = _run(**{"Round type": economy})
        assert not at.exception, at.exception


def test_round_type_options_include_round_counts():
    from c9scout.analysis import team_rounds

    at = _run()
    assert not at.exception, at.exception
    selections = {widget.label: widget.value for widget in at.selectbox}
    round_type = next(widget for widget in at.selectbox if widget.label == "Round type")
    options = [("All rounds", None), ("Pistol rounds", "pistol"), ("Eco rounds", "eco"),
               ("Force buys", "force"), ("Full buys", "full")]

    for label, economy in options:
        count = len(team_rounds(selections["Team"], selections["Map"], selections["Side"], economy))
        assert f"{label}  ·  {count} rounds" in round_type.options


def test_zero_round_type_shows_message():
    import pandas as pd

    from c9scout.analysis import ECONOMY_TYPES, round_economy, table, team_rounds

    rounds = table("rounds")
    team_sides = pd.concat([
        rounds[["game_id", "round", "map", "def_team_id"]].rename(columns={"def_team_id": "team_id"})
        .assign(side="defender"),
        rounds[["game_id", "round", "map", "atk_team_id"]].rename(columns={"atk_team_id": "team_id"})
        .assign(side="attacker"),
    ]).drop_duplicates()
    economy = round_economy()[["game_id", "round", "team_id", "economy"]]
    typed_rounds = team_sides.merge(economy, on=["game_id", "round", "team_id"])
    present = set(typed_rounds.groupby(["team_id", "map", "side", "economy"]).size().index)
    candidate = next(
        ((team, map_name, side, kind)
         for team, map_name, side in team_sides[["team_id", "map", "side"]].drop_duplicates().itertuples(index=False, name=None)
         if team not in {"79", "3429"}
         for kind in ECONOMY_TYPES
         if (team, map_name, side, kind) not in present),
        None,
    )
    assert candidate is not None, "expected a team/map/side with no rounds of at least one type"

    team, map_name, side, kind = candidate
    assert team_rounds(team, map_name, side, kind).empty
    at = _run(**{"Team": team, "Map": map_name, "Side": side, "Round type": kind})

    assert not at.exception, at.exception
    type_label = {"pistol": "pistol rounds", "eco": "eco rounds", "force": "force buys", "full": "full buys"}[kind]
    assert any("no rounds of type" in message.value.lower() and type_label in message.value.lower() for message in at.info)


def test_operator_time_windows_render():
    for window in ["20-40s", "40s+"]:
        at = _run(**{"Round time": window})
        assert not at.exception, at.exception
