# AI workflow: how Habitual was built with JetBrains tools

Habitual is a solo project. This page shows where JetBrains tools did real work, what the agent got
right, and what we had to correct. Every claim points to a commit or a file in this repository.

## 1. PyCharm 2026.3: inspections as a quality gate

We ran PyCharm's code inspections over the whole project from the command line (`inspect.bat`, profile
committed in `.idea/inspectionProfiles/C9_Scout.xml`). They caught three real problems:

- a `None` comparison in the ETL that silently matched nothing,
- shadowed names in the analysis code,
- `numpy` used directly without being declared as a dependency.

All three were fixed in commit `6ff76ed`.

## 2. Junie in PyCharm through JetBrains Air

Late in the build we handed six self-contained tasks to **Junie** (Junie Lite, the free tier) from
the **Air agents panel** inside PyCharm 2026.3.

![Junie in the Air agents panel in PyCharm](docs/ai_showcase/1_junie_in_air.png)

### Guidelines first

Before the first task we wrote [`.junie/guidelines.md`](.junie/guidelines.md) (commit `c49d73b`). It
tells Junie the rules that matter most for this project:

- the GRID data is licensed for the hackathon only: never copy or commit it, aggregates only,
- run everything with `uv`, never add or upgrade dependencies,
- every number shown to a coach keeps its evidence (rounds, maps, Wilson range),
- add a test for every behaviour change and keep the full suite green.

Each task prompt started with "Read .junie/guidelines.md first", and Junie's session log shows it
opened that file before touching any code.

### The three tasks

| # | Task given to Junie | What Junie did | Files |
|---|---|---|---|
| 1 | Review the one-page brief for edge cases (no repeated spots, no Operator rounds, Operator rounds without clustered positions, HTML characters in team names) and add tests | Wrote `tests/test_brief.py` **first**, ran it, saw it **fail**, then fixed `c9scout/brief.py` (no empty `<ul>` when there are no positions, a clear "No clustered Operator positions" line, escaping) and ran the full suite | `c9scout/brief.py`, `tests/test_brief.py` |
| 2 | Add a command-line way to make a brief without opening the app | Added `python -m c9scout.brief --team ... --map ... --side ... --economy ... --out ...` with case-insensitive matching and clear errors, tests that mock the data layer, and a README section. Again: tests first, a failing run, then the code | `c9scout/brief.py`, `tests/test_brief_cli.py`, `README.md` |
| 3 | Review `c9scout/` and `app.py` the way PyCharm's inspections would, fix real problems only, no behaviour changes | Ran targeted checks for unused imports, shadowing and missing annotations, typed `app.stat`'s column argument, and found a real bug: if a player's name is missing from the metadata, the Operator holder became `NaN`. It now falls back to the player ID, with a regression test | `app.py`, `c9scout/analysis.py`, `tests/test_analysis_edge_cases.py` |
| 4 | Show how many rounds each Round type option covers, like the Map selector shows maps | The selector now reads "Full buys · 83 rounds", computed once per option and reused for the report, with a test that checks all five labels against `team_rounds` | `app.py`, `tests/test_app_smoke.py` |
| 5 | Find every division by a count that can be zero (a team may have no eco rounds on a map) and show a clear message instead of a crash or `NaN` | Guarded the Operator stats, the Track record cards and the backtest summary; added a "no rounds of this type" message. Its test searches the real data for a team, map and side with zero rounds of some type and runs the whole app on it | `app.py`, `c9scout/backtest.py`, two test files |
| 6 | Check that the track-record numbers quoted in README.md and the Devpost text match the backtest | Wrote `tests/test_docs_numbers.py`, which recomputes 13,837 checks / 118 teams / 13 maps, the 80–100% calibration row and the 32% Brier gain from `derived/backtest.parquet`. Every quoted number matched, so no document changed; the test now guards them | `tests/test_docs_numbers.py` |

![Junie's result for task 3: files changed and 56 tests passing](docs/ai_showcase/2_junie_task3_result.png)

Tasks 1–3 are in commit `de9eb6b`, tasks 4–6 in `3029a29`, `b7a4ff0` and `faaf3fd` (all titled
"Junie (Air in PyCharm): ..."). The suite went from 47 to **60 tests**, all passing.

![Task 4: the prompt and Junie's result in the Air panel](docs/ai_showcase/3_junie_task4_prompt_and_result.png)

### Review: what we kept and what we changed

We read every diff before committing and ran the full test suite ourselves.

- Kept: all six tasks. We also ran the new command on the real data
  (`--team NRG --map lotus --side defender --economy full`): it produced the same numbers as the app
  (62 of 83 rounds for the razorvine at C Main).
- Changed: in task 1 Junie HTML-escaped the team name in the **Markdown** brief too. That's right for
  the HTML brief, but the Markdown brief gets pasted into team chat, where `&amp;` would show up
  literally. We reverted that one line and updated its test (commit `283174b`).

### What we learned

- A short guidelines file did most of the steering. Junie respected the data rule and the
  "no new dependencies" rule without being reminded in each prompt.
- Junie worked test-first on its own in the first three tasks: the first test run failed, and only
  then did it change the code.
- Small, well-scoped tasks with a clear "done" condition ("run the full suite and make sure it
  passes") worked best.
- Practical note: PyCharm must be started normally (not from inside another tool's process), or Air
  can't start new agent sessions.
- Practical note: Junie Lite runs inside the IDE. The Junie CLI with an API key needs a paid
  JetBrains AI plan, so for the free tier we ran everything from the Air panel in PyCharm.

## 3. Other AI tools, for transparency

Most of the analysis code, the backtest and the app were written with an AI coding agent outside
JetBrains (OpenCode with Anthropic's Claude), always checked against the data and the tests. The
narration in the demo video uses an AI copy of the author's own voice, made with his consent.
