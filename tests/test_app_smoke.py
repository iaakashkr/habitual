"""Smoke test: the app renders for a few teams, maps and sides without errors (needs derived/)."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"
pytestmark = pytest.mark.skipif(not (APP.parent / "derived" / "rounds.parquet").exists(), reason="run the ETL first")


def _run(**choices) -> AppTest:
    at = AppTest.from_file(str(APP), default_timeout=600)
    at.run()
    for label, value in choices.items():
        widget = next(w for w in [*at.sidebar.radio, *at.sidebar.selectbox] if w.label == label)
        widget.set_value(value)
        at.run()
    return at


def test_default_view_renders():
    at = _run()
    assert not at.exception, at.exception


def test_self_scout_attacker_renders():
    at = _run(**{"Scout": "Ourselves (self-scout)", "Side": "attacker"})
    assert not at.exception, at.exception
    assert "Cloud9" in at.title[0].value


def test_game_changers_roster_renders():
    at = _run(**{"Our roster": "3429"})
    assert not at.exception, at.exception
