# Habitual

Pre-match VALORANT scouting for Cloud9 and Cloud9 GC coaches. Habitual reads the official GRID match
data and answers the two questions coaches usually scrub VODs for:

- **Utility placement**: where a team sets trapwires, alarmbots, cameras, walls and other placed
  utility, by map, side and round time.
- **Operator tendencies**: how often they buy it, who holds it, where that player sets up early in the
  round, and where their Operator kills come from.

Every pattern shows its evidence: how many rounds and maps it is based on, a likely range (95% Wilson
interval), who uses it and when, and a counter the coach can plan around. Everything can be split by
round type (pistol, eco, force, full buy), and each report downloads as a one-page brief (HTML to print
to PDF, or Markdown to paste into team chat). The **About the data** tab lists what the app does not know.

## It checks itself

A tendency is only useful if it shows up again next time. The **Track record** tab replays history:
for every team and map, spots are learned from earlier maps only and checked on the next map that team
played (13,837 checks across 118 teams and 13 maps).

The raw past rate turned out to overstate habits: a spot used in 90% of past rounds showed up in about
72% of the next map's rounds. So each spot also gets a **next-map forecast**, which pulls the team's
rate toward the league rate at the same spot, more strongly when the sample is small:

```
forecast = 0.7 * (k + 10 * league) / (n + 10) + 0.3 * league
```

`k` of `n` rounds used the spot; `league` is how often other teams use the same utility within 5 m of
it. With this, forecasts of 80–100% showed up in 89% of next-map rounds, 60–80% in 73%, and the error
(Brier score) is about 32% lower than guessing from the league rate. The two weights were checked out of
sample: fitted on half the teams, they gave the same gain on the other half (`scripts/tune_shrinkage.py`).

## Run it

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
# 1. Get the official hackathon data next to this folder (it is never copied into this repo)
git clone --filter=blob:none --sparse https://github.com/cloud9esports/stl-hackathon-2026-grid-starter.git ../stl-hackathon-2026-grid-starter
git -C ../stl-hackathon-2026-grid-starter sparse-checkout set meta val val-ability-supplements

# 2. Build the local tables (written to derived/, which is git-ignored)
uv sync
uv run python -m c9scout.etl        # ~15 min, all 857 series
uv run python -m c9scout.backtest   # track record, ~1 h on one core

# 3. Open the app
uv run streamlit run app.py
```

Set `STL_DATA_DIR` if the data lives somewhere else. Tests: `uv run pytest` (needs `derived/`).

## Brief from the command line

Create a brief without opening the app. Use a `.md` output path for Markdown; any other extension writes HTML:

```bash
uv run python -m c9scout.brief --team "NRG" --map lotus --side defender --economy full --out brief.html
```

Use `--economy all`, `pistol`, `eco`, `force`, or `full` (`all` is the default). Team and map names are matched
case-insensitively; the team and map must exist in the local data.

## How it works

| Step | File |
|---|---|
| Stream every GRID feed and ability supplement once; keep rounds (end of buy phase, winner, sides), loadouts, kills with positions and weapon, ability casts with 3D position and aim, and Operator holders' positions | `c9scout/etl.py` |
| Cluster placed utility per team/map/side (DBSCAN, 3.5 m), count the rounds each spot is used in, Wilson interval, nearest map callout, league rate and next-map forecast | `c9scout/analysis.py` |
| Operator profile: buy rate on non-pistol rounds, main holder, where they stand per round in a time window, Operator kills | `c9scout/analysis.py` |
| Learn-on-the-past, test-on-the-next check | `c9scout/backtest.py` |
| Round types from each team's loadout at the end of the buy phase (pistol = rounds 1 and 13, eco < 7,500, force < 19,000, otherwise full) | `c9scout/analysis.py` |
| Counter ideas tied to each pattern | `c9scout/counters.py` |
| One-page brief (HTML and Markdown) | `c9scout/brief.py` |
| Minimaps, callouts and coordinates (valorant-api.com) | `c9scout/maps.py`, `c9scout/plots.py` |
| Coach UI (Streamlit) | `app.py`, `c9scout/theme.py` |

Positions of placed utility are the caster's position at the moment of the cast (from the ability
supplement), which for trapwires, alarmbots and sensors is within a few metres of where it sits. Thrown
or line utility (Viper's wall, for example) is shown where it was cast from.

## Tools

- **PyCharm** (JetBrains): code inspections were run over the project with PyCharm's command-line
  inspector (`inspect.bat`, profile in `.idea/inspectionProfiles/C9_Scout.xml`). They found a `None`
  comparison in the ETL, shadowed names, and `numpy` used without being declared as a dependency; all
  fixed in commit `6ff76ed`.
- **Junie** (JetBrains' AI coding agent, Junie Lite via the Air agents panel in PyCharm) did six tasks:
  brief edge cases with tests, the command-line brief, and an inspection-style cleanup that found a
  missing-name bug, plus round counts in the Round type menu, guards for empty round types, and a
  test that keeps the documented numbers honest. Guidelines in `.junie/guidelines.md`; full story with screenshots in
  [AI_SHOWCASE.md](AI_SHOWCASE.md).
- An AI coding agent helped write and test the code; every number in the app and the video was checked
  against the data.

## Data and licence

Code: MIT. The GRID data is licensed only for this hackathon and is not in this repository: the app
reads your local clone of the official data repository, and everything it builds goes to `derived/` and
`cache/`, which are git-ignored.

VALORANT is a trademark of Riot Games, Inc. Habitual is not endorsed by Riot Games.
