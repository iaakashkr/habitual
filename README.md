# C9 Scout

Tactical scouting for Cloud9's VALORANT and Game Changers coaches. C9 Scout turns official GRID match
data into the two things coaches spend hours scrubbing VODs for:

- **Utility placement**: where an opponent sets trapwires, alarmbots, cameras, walls and other placed
  utility, by map, side and round time.
- **Operator tendencies**: how often they buy it, who holds it, where that player sets up early in the
  round, and where their Operator kills come from.

Every pattern comes with its evidence: the number of rounds and maps behind it and a likely range
(95% Wilson interval), so a coach can tell a habit from a coincidence.

## What makes it different: it checks itself

A tendency is only useful if it shows up again in the next match. The **Does it hold?** tab replays
history: for every team and map it learns spots from earlier maps only, then checks them on the next
map that team played. The result is shown as a calibration table (patterns seen in 80% of past rounds
should show up in about 80% of the next map's rounds) and as each team's own track record.

## Run it

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
# 1. Get the official hackathon data next to this folder (it is never copied into this repo)
git clone --filter=blob:none --sparse https://github.com/cloud9esports/stl-hackathon-2026-grid-starter.git ../stl-hackathon-2026-grid-starter
git -C ../stl-hackathon-2026-grid-starter sparse-checkout set meta val val-ability-supplements

# 2. Build the local tables (about 10 minutes; written to derived/, which is git-ignored)
uv sync
uv run python -m c9scout.etl
uv run python -m c9scout.backtest

# 3. Open the app
uv run streamlit run app.py
```

Set `STL_DATA_DIR` if the data lives somewhere else.

## How it works

| Step | File |
|---|---|
| Stream every GRID feed and ability supplement once, keep rounds, loadouts, kills, ability casts and Operator positions | `c9scout/etl.py` |
| Cluster placed utility per team/map/side (DBSCAN, 3.5 m), count the rounds each spot is used in, add Wilson intervals and the nearest map callout | `c9scout/analysis.py` |
| Operator profile: buy rate, holder, early-round positions per round, Operator kills | `c9scout/analysis.py` |
| Learn-on-the-past / test-on-the-next check | `c9scout/backtest.py` |
| Counter ideas tied to each pattern | `c9scout/counters.py` |
| Minimaps and coordinates (valorant-api.com) | `c9scout/maps.py`, `c9scout/plots.py` |
| Coach UI | `app.py` |

## Data and licence

The GRID data is licensed only for this hackathon. This repository contains no data: the app reads
from your local clone of the official data repository, and everything it builds goes to `derived/`
and `cache/`, which are git-ignored.

VALORANT is a trademark of Riot Games, Inc. C9 Scout isn't endorsed by Riot Games.
