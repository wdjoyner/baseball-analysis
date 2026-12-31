# Python workflow for refreshing the MLB error-analysis report

The original 2023 PDF and the SageMath library remain unchanged.
The new Python route is intended for 2023–2026 regular seasons.

## What to use

- `retrosheet_states.py`: standard-library Python port of the canonical
  state parser on main, including extra-inning runner records.
- `tests/check_against_chadwick.py`: independent comparison of the Python
  state engine against Chadwick, play by play and final score.
- `export_errors.py`: Python CSV exporter, using the Chadwick cwevent and
  cwgame executables for error credits and event fields.
- `baseball_retrosheet.sage` and `run_season.sage`: preserved for the
  legacy Sage workflow, graphs and historical-style logs.

The exporter itself needs no SageMath or third-party Python packages.
It does require Chadwick executables on PATH; therefore the entire
export pipeline is Sage-free but not exclusively Python code.
The separate state engine has no external dependencies. The older
graph, ranking, plotting and narrative functions have not been ported.

The original uploaded baseball2.py is not a standalone Python port;
it was part of the older Sage-era implementation. The uploaded
baseball0.sage, baseball1.sage and baseball.sage contain other historical
statistics; baseball2.sage and baseball2b.sage contain superseded event
parsers. The location-code diagram is already available in the Sage
library. baseball_summary.sage is an optional narrative helper and
not needed for the new exports. Keep the originals for provenance.

## Setup

Python 3.9+ and Chadwick are required for the new command-line workflow.
On macOS install Chadwick with `brew install chadwick`; on Linux see
https://github.com/chadwickbureau/chadwick for build instructions.

Download each regular-season event archive from
https://www.retrosheet.org/game.htm, including TEAM and roster files.
Keep each year in a separate folder:

    mkdir -p data/2026/events
    curl --fail --location https://www.retrosheet.org/events/2026eve.zip -o data/2026/2026eve.zip
    unzip -o data/2026/2026eve.zip -d data/2026/events

If the URL changes, follow the official download page. Repeat for
2023, 2024, 2025, keeping the release provenance.

## Tests and exports

See [M1-VALIDATION.md](M1-VALIDATION.md) for the automated validation gate,
including the optional `--gamelog` cross-check against Retrosheet game logs.

From the repository root:

    python3 -m unittest discover -s tests -p 'test_python_refresh.py'
    python3 tests/check_against_chadwick.py 2026 data/2026/events
    python3 export_errors.py 2026 data/2026/events results/2026

Require zero game-state mismatches before using the state engine.
The exporter checks source game-ID coverage and per-game runs and
errors against cwgame. Repeat these checks for every season,
including 2023, before publishing. The exporter refuses to overwrite
an existing output directory. It expects 30 regular-season team files.

The test suite and full season checks have been provided but have
not been executed in the authoring environment, which lacks Chadwick
and direct GitHub access. This is a draft, not a verified data release.

## CSV outputs

| File | Meaning |
|---|---|
| team_summary.csv | Counts and rates by home club and fielding side. |
| state_summary.csv | Counts and rates for each of the 24 base-out states. |
| position_summary.csv | Individual error credits by fielding position. |
| error_plays.csv | One record per play involving errors, with game ID, teams, pre-play state, event, outs on play, final base mask, runs and error positions. |
| manifest.json | Input file SHA-256 hashes, totals and validation scope. |

The field numbers used by the exporter follow
https://chadwick.readthedocs.io/en/stable/cwevent.html
and https://chadwick.readthedocs.io/en/stable/cwgame.html.
Extended field numbering is version-dependent; verify it if upgrading
Chadwick. Game-total comparisons are consistency checks within Chadwick,
not independent verification against official box scores.

A play is a non-NP event emitted by cwevent, not necessarily a plate
appearance. Error plays count events; errors count individual credits.
Error-play rates use all events in the same stratum as the denominator.
The visitor row for BAL is visiting teams' defense in BAL home games,
not BAL's road defense. The end base mask uses bits 1, 2, 4. The
runs_on_error_plays column measures actual runs on such events,
not runs causally attributable to errors. Later-half-inning runs
may overlap and must not be summed across error events.

## Updating the PDF

Regenerate 2023 first and reconcile discrepancies with the published
tables before comparing 2024–2026. The old routine uses a fixed
character offset to detect the batting side (wrong for double-digit
innings), has inconsistent home/visitor naming and sometimes counts
only the first error on a play. Do not force the new totals to match
the old report. Use the new CSVs as the basis for revised tables;
the PDF itself and its LaTeX source have not been updated.

Optional: use the original Sage commands in README.md for historical
logs and graph analysis, but use the structured CSVs for new statistics.
