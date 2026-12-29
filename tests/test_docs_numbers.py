import re
from pathlib import Path

import pandas as pd
import pytest

from c9scout.analysis import forecast

ROOT = Path(__file__).resolve().parents[1]
BACKTEST = ROOT / "derived" / "backtest.parquet"
DOCS = [ROOT / "README.md", ROOT / "docs" / "devpost.md"]

pytestmark = pytest.mark.skipif(not BACKTEST.exists(), reason="run the backtest first")


def _assert_document_values(text: str, pattern: str, expected: int, description: str) -> None:
    actual = [int(value.replace(",", "")) for value in re.findall(pattern, text, flags=re.IGNORECASE)]
    assert actual, f"{description} not found in document"
    assert all(value == expected for value in actual), f"{description} should be {expected}, found {actual}"


def test_track_record_numbers_in_docs_match_backtest():
    bt = pd.read_parquet(BACKTEST).dropna(subset=["observed"])
    bt = bt[bt["test_rounds"] >= 5].copy()
    bt["forecast"] = [
        forecast(round(predicted * rounds), rounds, baseline)
        for predicted, rounds, baseline in zip(
            bt["predicted"], bt["train_rounds"], bt["baseline"], strict=True
        )
    ]

    bins = pd.cut(
        bt["forecast"],
        [0, 0.2, 0.4, 0.6, 0.8, 1.0001],
        labels=["0–20%", "20–40%", "40–60%", "60–80%", "80–100%"],
        include_lowest=True,
    )
    calibration = bt.groupby(bins, observed=True)["observed"].mean()
    brier_forecast = ((bt["forecast"] - bt["observed"]) ** 2).mean()
    brier_league = ((bt["baseline"] - bt["observed"]) ** 2).mean()
    error_gain = 1 - brier_forecast / brier_league

    counts_pattern = r"([\d,]+) checks across ([\d,]+) teams and ([\d,]+) maps"
    high_forecast_pattern = r"80[–-]100%[^.\n]*?([\d,]+)%[^.\n]*?rounds"
    mid_forecast_pattern = r"60[–-]80%[^.\n]*?([\d,]+)%"
    error_gain_pattern = r"about\s+([\d,]+)%\s+lower(?:\s+error)?\s+than\s+(?:guessing from the league rate|a league guess)"

    for path in DOCS:
        text = path.read_text(encoding="utf-8")
        counts = re.findall(counts_pattern, text)
        expected_counts = (len(bt), bt["team_id"].nunique(), bt["map"].nunique())
        assert counts, f"Track record counts not found in {path.relative_to(ROOT)}"
        assert all(tuple(int(value.replace(",", "")) for value in row) == expected_counts for row in counts)
        _assert_document_values(
            text,
            high_forecast_pattern,
            int(f"{calibration.loc['80–100%']:.0%}".removesuffix("%")),
            "80–100% seen rate",
        )
        _assert_document_values(
            text, error_gain_pattern, int(f"{error_gain:.0%}".removesuffix("%")), "Brier-score gain"
        )

    readme = DOCS[0].read_text(encoding="utf-8")
    _assert_document_values(
        readme,
        mid_forecast_pattern,
        int(f"{calibration.loc['60–80%']:.0%}".removesuffix("%")),
        "60–80% seen rate",
    )