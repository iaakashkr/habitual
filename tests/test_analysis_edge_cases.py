"""Analysis checks for incomplete player metadata."""

from types import SimpleNamespace

import pandas as pd

from c9scout import analysis


def test_operator_profile_falls_back_to_player_id_when_name_is_missing(monkeypatch):
    monkeypatch.setattr(
        analysis,
        "team_rounds",
        lambda *args, **kwargs: pd.DataFrame({"game_id": ["game-1"] * 3, "round": [2, 3, 4]}),
    )
    player_rounds = pd.DataFrame({
        "team_id": ["team-1"] * 3, "has_operator": [True] * 3, "game_id": ["game-1"] * 3,
        "round": [2, 3, 4], "player_id": ["player-1"] * 3,
    })
    positions = pd.DataFrame({
        "game_id": ["game-1"] * 3, "round": [2, 3, 4], "player_id": ["player-1"] * 3,
        "t": [1.0] * 3, "x": [100.0, 110.0, 120.0], "y": [200.0, 210.0, 220.0],
    })
    empty_kills = pd.DataFrame(columns=["killer_team_id", "map", "weapon", "game_id", "round"])

    def table(name):
        return {
            "player_rounds": player_rounds,
            "op_positions": positions,
            "kills": empty_kills,
        }[name]

    monkeypatch.setattr(analysis, "table", table)
    monkeypatch.setattr(analysis, "table_player_names", lambda: {})
    monkeypatch.setattr(analysis, "get_map", lambda _: SimpleNamespace(callout=lambda x, y: "A site"))

    profile = analysis.operator_profile("team-1", "ascent", "defender")

    assert profile.holders == [("player-1", 3)]
    assert profile.spots[0].label == "player-1"
    assert "player-1" in profile.sentences("Team")[0]


def test_backtest_summary_handles_empty_samples_without_nan():
    from c9scout.backtest import summary

    assert "No backtest results" in summary(pd.DataFrame())
    report = summary(pd.DataFrame([{
        "observed": 0.0, "test_rounds": 5, "predicted": 0.4, "baseline": float("nan"),
        "team_id": "team-1", "map": "ascent",
    }]))

    assert "no spots met the 60% past-round threshold" in report
    assert "correlation predicted vs next map: unavailable" in report
    assert "'average team' guess: unavailable" in report
    assert "nan" not in report.lower()