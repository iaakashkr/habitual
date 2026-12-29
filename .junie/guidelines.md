# Guidelines for Junie

Habitual is a Streamlit app that turns official GRID VALORANT data into utility and Operator habits per
team, map, side and round type.

## Data rules (most important)

- The GRID data is licensed only for this hackathon. Never copy, print in full or commit any file from
  `../stl-hackathon-2026-grid-starter`, `derived/` or `cache/`. Aggregates (counts, rates) are fine.
- Do not add any network upload, hosting or telemetry.

## Code

- Python 3.12, run everything with `uv run ...`. Do not add or upgrade dependencies.
- Analysis lives in `c9scout/` (`analysis.py`, `backtest.py`, `brief.py`, `counters.py`, `maps.py`),
  the UI in `app.py` and `c9scout/theme.py`.
- Every number shown to a coach keeps its evidence: rounds used / rounds total, number of maps, and the
  95% Wilson range.
- UI style: dark navy theme, square corners, system fonts, no emojis.

## Tests

- `uv run pytest tests -q -p no:cacheprovider` (needs `derived/`, which exists locally).
- Add a test for every behaviour change. Keep the full suite green before finishing.
