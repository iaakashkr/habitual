"""Command-line scouting brief checks."""

import pandas as pd
import pytest

from c9scout import analysis
from c9scout.analysis import OperatorProfile
from c9scout.brief import main


def _mock_sources(monkeypatch, teams=None, maps=None):
    monkeypatch.setattr(
        analysis,
        "teams",
        lambda: pd.DataFrame(teams or [("nrg-id", "NRG", "10")], columns=["team_id", "name", "series_count"]),
    )
    monkeypatch.setattr(analysis, "games", lambda: pd.DataFrame({"map": maps or ["Lotus", "Ascent"]}))
    calls = {}

    def team_rounds(team_id, map_name, side, economy):
        calls["rounds"] = (team_id, map_name, side, economy)
        return pd.DataFrame({"game_id": ["game-1", "game-2"]})

    def utility_spots(team_id, map_name, side, min_rate, economy):
        calls["spots"] = (team_id, map_name, side, min_rate, economy)
        return []

    def operator_profile(team_id, map_name, side, economy):
        calls["operator"] = (team_id, map_name, side, economy)
        return OperatorProfile(map_name, side, 2, 0, [], [], pd.DataFrame())

    monkeypatch.setattr(analysis, "team_rounds", team_rounds)
    monkeypatch.setattr(analysis, "utility_spots", utility_spots)
    monkeypatch.setattr(analysis, "operator_profile", operator_profile)
    return calls


@pytest.mark.parametrize(("suffix", "expected"), [
    (".md", "# NRG · Lotus · Defense"),
    (".txt", "<!doctype html>"),
])
def test_cli_writes_brief_with_case_insensitive_team_and_map(tmp_path, monkeypatch, suffix, expected):
    calls = _mock_sources(monkeypatch)
    output = tmp_path / f"report{suffix}"

    result = main([
        "--team", "nRg", "--map", "lOtUs", "--side", "defender", "--economy", "full", "--out", str(output),
    ])

    assert result == 0
    assert expected in output.read_text(encoding="utf-8")
    assert "2 rounds across 2 maps" in output.read_text(encoding="utf-8")
    assert calls["rounds"] == ("nrg-id", "Lotus", "defender", "full")
    assert calls["spots"] == ("nrg-id", "Lotus", "defender", 0.3, "full")
    assert calls["operator"] == ("nrg-id", "Lotus", "defender", "full")


def test_cli_reports_unknown_team(tmp_path, monkeypatch, capsys):
    _mock_sources(monkeypatch, teams=[("other-id", "Other", "10")])

    with pytest.raises(SystemExit) as error:
        main(["--team", "Missing", "--map", "Lotus", "--side", "defender", "--out", str(tmp_path / "x.html")])

    assert error.value.code == 2
    assert "Team not found: Missing" in capsys.readouterr().err


def test_cli_reports_unknown_map(tmp_path, monkeypatch, capsys):
    _mock_sources(monkeypatch)

    with pytest.raises(SystemExit) as error:
        main(["--team", "NRG", "--map", "Missing", "--side", "defender", "--out", str(tmp_path / "x.html")])

    assert error.value.code == 2
    assert "Map not found: Missing" in capsys.readouterr().err