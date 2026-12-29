# Devpost submission text: Habitual

## Project name
Habitual

## Tagline (max ~200 chars)
Pre-match VALORANT scouting for Cloud9: where opponents set utility and hold the Operator, with the evidence behind every pattern and a forecast checked against real matches.

## Category
Category 1 (VAL/GC): VALORANT Tactical Scouting, Utility Placement & Operator Profiler

## About the project

### Inspiration
Before a match, coaches spend hours scrubbing VODs to answer two questions: where does the other team put its utility, and where does its Operator player sit? The official GRID data records every ability cast with the caster's exact position, so those answers can come from data instead of footage. We also wanted to be honest about one thing most scouting tools skip: whether a "habit" from past matches actually repeats.

### What it does
Pick a Cloud9 roster (VCT Americas or Game Changers), an opponent (teams that played Cloud9 are listed first), a map, a side and, if you want, a round type (pistol, eco, force or full buy).

- **Report**: the map shows the setups a team repeats most. Each one says what it is, where (map callout), how often (for example "74 of 117 rounds, 11 maps, range 54–71%"), who places it, when (buy phase or seconds into the round), a next-map forecast, and a counter the coach can plan around. The report downloads as a one-page brief: HTML to print to PDF, or Markdown to paste into team chat.
- **Utility**: filter by round time (buy phase, 0–20 s, 20–40 s, 40 s+) and by utility type. Every spot lists rounds, rate, forecast and range.
- **Operator**: how often they have an Operator on non-pistol rounds, who holds it, where that player stands in each round-time window, and where their Operator kills come from.
- **Self-scout**: the same analysis on Cloud9, to see where we have become predictable.
- **Track record**: the tool's own backtest, so a coach can see how much to trust a forecast.
- **About the data**: what the tool does not know (cast position, not landing point; 1 Hz movement on some events; our own round-type thresholds).

Example insights it finds:
- "NRG sets Vyse razorvine at C Main on Lotus in 63% of defense rounds (74/117 rounds, 11 maps)."
- "MIBR has an Operator in 49% of non-pistol defense rounds on Split (45/91); aspas holds it 96% of the time, most often at A Tower in the first 20 seconds."

### How we built it
1. **ETL** (`c9scout/etl.py`): streams all 857 GRID VALORANT series and the ability supplement once, in parallel, and keeps five small tables: rounds (end of buy phase, winner, attacking and defending team), player loadouts at round start, kills (killer and victim positions, weapon, time into the round), 1.44 million ability casts with 3D position and aim, and positions of players who started the round with an Operator.
2. **Spots** (`c9scout/analysis.py`): for each team, map and side, placed utility is clustered with DBSCAN (3.5 m). A spot's rate is the share of the team's rounds on that map and side with a cast there, shown with a 95% Wilson interval and the nearest map callout.
3. **Operator profile**: buy rate on non-pistol rounds, main holder, the holder's median position per round within a time window (clustered), and Operator kills.
4. **Backtest** (`c9scout/backtest.py`): for every team and map, spots are learned from earlier maps only and checked on the team's next map; 13,837 checks across 118 teams and 13 maps.
5. **Forecast**: the backtest showed raw past rates overstate habits (90% in the past became about 72% next map). Each spot's forecast therefore pulls the team's rate toward the league rate at the same spot, more when the sample is small: `0.7 × (k + 10 × league) / (n + 10) + 0.3 × league`. Forecasts of 80–100% then showed up in 89% of next-map rounds, and the error is about 32% lower than guessing from the league rate. We checked the two weights out of sample: fitted on half of the teams, they gave the same gain on the other half.
6. **Round types** (`c9scout/analysis.py`): GRID has no economy label, so each team's total loadout at the end of the buy phase decides it: rounds 1 and 13 are pistol, under 7,500 eco, under 19,000 force, otherwise full buy.
7. **App** (`app.py`): Streamlit with Plotly minimaps (coordinates and callouts from valorant-api.com), plain tables, and a counter idea for each pattern.

The data never leaves the coach's machine: the app reads a local clone of the official data repository, and the code repository contains no data.

### Challenges we ran into
- The feed's `seriesState` is partial on most events, so positions and loadouts had to be taken from the right events (full states at the end of the buy phase, partial states for positions) and merged per round.
- The first backtest was humbling: raw rates were overconfident and no better than a league average. Adding the evidence-weighted forecast fixed calibration, and we kept the honest numbers in the app.
- Rolled-back maps, rounds with substitutes and 1 Hz movement samples in VCT Americas 2025 all needed handling so they don't distort rates.

### Accomplishments that we're proud of
- Every number in the app shows its sample size and range, so a coach can tell a habit from a coincidence.
- The tool checks itself: a calibration table built from thousands of real "predict the next map" tests.

### What we learned
Most of a scouting insight's value is in knowing how far to trust it. Small samples need to be pulled toward what the league does, and showing that openly makes the tool more useful, not less.

### What's next
- Estimate landing spots for thrown utility from the aim direction.
- Post-plant positions and retake setups.

## Built with
python, pandas, scikit-learn, duckdb, pyarrow, streamlit, plotly, grid, valorant-api, pycharm, junie, jetbrains-air

## Links
- Code: https://github.com/iaakashkr/habitual
- Video: (new YouTube link: add after re-upload)
- Working project: repository with install instructions (judge-accessible build per the rules); runs locally against the official data clone.

## Methodology write-up (short)
Habitual turns GRID event data into utility and Operator tendencies per team, map and side. Placed utility is clustered by caster position (DBSCAN, 3.5 m); each spot's rate is the share of the team's rounds with a cast there, with a 95% Wilson interval. Operator tendencies use loadouts at the end of the buy phase and holders' positions per round in 0–20 s, 20–40 s and 40 s+ windows. A backtest (learn on earlier maps, test on the next map; 13,837 checks) showed raw rates overstate habits, so each spot also gets a next-map forecast that shrinks the team rate toward the league rate at the same spot based on sample size; this is calibrated (80–100% forecasts seen in 89% of rounds) and has about 32% lower error than a league guess, validated out of sample across teams.

## Tooling explanation (JetBrains)
- PyCharm 2026.3: we ran PyCharm's code inspections over the project with its command-line inspector (`inspect.bat`, profile committed in `.idea/inspectionProfiles/C9_Scout.xml`). They flagged a `None` comparison in the ETL, shadowed names, and `numpy` used without being declared as a dependency; these were fixed in commit 6ff76ed.
- Junie (Junie Lite in PyCharm, via the JetBrains Air agents panel): six reviewed tasks guided by `.junie/guidelines.md` (brief edge cases with tests, a command-line brief, an inspection-style cleanup that found a missing-player-name bug, round counts in the Round type menu, guards for empty round types, and a test that the documented numbers match the backtest), commits de9eb6b, 3029a29, b7a4ff0, faaf3fd. Write-up: https://github.com/iaakashkr/habitual/blob/main/AI_SHOWCASE.md
- An AI coding agent (OpenCode with Anthropic's Claude) helped write and test the rest of the code; all numbers were checked against the data.
