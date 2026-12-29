"""Scouting brief rendering edge cases."""

import pandas as pd

from c9scout.analysis import OperatorProfile
from c9scout.brief import brief_html, brief_markdown


def _brief(op: OperatorProfile, spots=None, team="Team") -> tuple[str, str]:
    args = (team, "ascent", "defender", "All rounds", 4, 1, spots or [], op)
    return brief_markdown(*args), brief_html(*args)


def _operator_profile(rounds_total=4, op_rounds=0, holders=None, spots=None) -> OperatorProfile:
    return OperatorProfile(
        map="ascent",
        side="defender",
        rounds_total=rounds_total,
        op_rounds=op_rounds,
        holders=holders or [],
        spots=spots or [],
        kills=pd.DataFrame(),
    )


def test_brief_reports_no_repeated_spots():
    markdown, html = _brief(_operator_profile())

    assert "Nothing repeats in 30% or more of rounds in this sample." in markdown
    assert "Nothing repeats in 30% or more of rounds in this sample." in html


def test_brief_reports_no_operator_rounds():
    markdown, html = _brief(_operator_profile())

    assert "No Operator rounds in this sample." in markdown
    assert "No Operator rounds in this sample." in html


def test_brief_reports_operator_rounds_without_clustered_positions():
    op = _operator_profile(op_rounds=2, holders=[("Player", 2)])

    markdown, html = _brief(op)

    assert "No clustered Operator positions in the first 20 seconds." in markdown
    assert "No clustered Operator positions in the first 20 seconds." in html
    assert "<ul></ul>" not in html


def test_brief_escapes_html_characters_in_team_name():
    markdown, html = _brief(_operator_profile(), team="A&B <Crew>")

    assert "# A&B <Crew>" in markdown  # plain text for pasting into chat
    assert "<h1>A&amp;B &lt;Crew&gt;" in html