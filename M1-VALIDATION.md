# M1 — validation of the Python refresh

## Scope and status

PR #1 supplied the Python state engine and Chadwick-based export. M1
adds a reproducible validation gate before any statistics are published.
No changes to the historical SageMath implementation, PDF, or statistical
definitions of the paper are made here.

## Three validation layers

1. Synthetic Python tests: base-out states, extra-inning placement,
   home-team-bats-first, multi-error plays, final-play score deltas,
   missing and duplicate games, game-log fields, zero denominators, and
   full CSV aggregation with mocked Chadwick outputs.
2. For every regular-season game, compare the Python pre-play state,
   per-play run delta, post-play base-out state (or half-inning reset)
   and final score against Chadwick. Check exact game-ID coverage.
3. Export error data; compare per-game scores and individual error totals
   from cwevent with cwgame, then compare cwgame against the separately
   published Retrosheet game log. Game logs are an additional reference,
   not an independent scoring authority outside Retrosheet.

The GitHub Actions workflow runs the unit tests on Python 3.12, 3.13 and
3.14 and the four full-season jobs (2023–2026) on Python 3.12.
It records the upstream Chadwick commit and SHA-256 hashes of the source
archives. Chadwick is built from its current upstream branch, so exact
reproduction requires using the recorded commit and matching data hashes.

## Local reproduction

Install Chadwick (macOS: brew install chadwick; Linux: build as described
in REFRESH.md). From the root:

    python3 -m unittest discover -s tests -p 'test_*.py' -v
    for year in 2023 2024 2025 2026; do
        mkdir -p "data/$year/events" "data/$year/gamelogs"
        curl -fL "https://www.retrosheet.org/events/${year}eve.zip" -o "data/$year/events.zip" || exit 1
        curl -fL "https://www.retrosheet.org/gamelogs/gl${year}.zip" -o "data/$year/gamelogs.zip" || exit 1
        unzip -o "data/$year/events.zip" -d "data/$year/events" || exit 1
        unzip -o "data/$year/gamelogs.zip" -d "data/$year/gamelogs" || exit 1
        log=$(find "data/$year/gamelogs" -iname "GL${year}.TXT" -print -quit)
        python3 tests/check_against_chadwick.py "$year" "data/$year/events" || exit 1
        python3 export_errors.py "$year" "data/$year/events" "results/$year" --gamelog "$log" || exit 1
    done

Choose a fresh output directory for repeat exports.

## Acceptance criteria

- All synthetic tests pass.
- Each of the four seasons has zero game-state discrepancies.
- Every game ID is accounted for exactly once in the source and reference;
  per-game run and error totals agree with both Chadwick and the game log.
- Archive hashes, Chadwick revision and validation summaries are retained.
- Any discrepancies must be investigated, not suppressed or reclassified
  merely to obtain green checks.

## References

- https://chadwick.readthedocs.io/en/stable/cwevent.html
- https://chadwick.readthedocs.io/en/stable/cwgame.html
- https://www.retrosheet.org/game.htm
- https://www.retrosheet.org/gamelogs/glfields.txt

The authoring container has no network access or Chadwick executables.
Actual season-run results must come from the Actions logs or a local run.
The acceptance criteria are not yet certified as satisfied at submission.


## M1.1 — December 2026 grammar and CI correction

PR #2's run 52960504410 passed the Python 3.12/3.14 unit jobs and
the complete 2023–2025 season jobs. Python 3.9 failed at setup because
the Ubuntu 26.04 runner does not provide it. CI now uses 3.12–3.14;
this does not imply that the source is incompatible with older Python.

The 2026 exporter passed its game-log comparison (2429 games, 190100
plays, 2466 error plays), but the Python state engine disagreed in
two games:

| Game | Play | Event |
|---|---:|---|
| MIL202606270 | 20 | `K+SB2/DP.1X3(CS3(265))` |
| SEA202605180 | 2 | `W.1X3(CS3(15))` |

Retrosheet introduced nested stolen-base and caught-stealing advance
modifiers in its fall 2026 release:
https://www.retrosheet.org/fall2026release.html .
The updated event-file specification even uses the Seattle play as
an example: https://www.retrosheet.org/eventfile.htm .

The explicit advance identifies the runner by its original base.
The nested CS modifier provides fielding credits, not a new runner
identity. M1.1 extracts these credits and sends them through the
existing advance-credit logic. Successful SB modifiers do not alter
the already explicit advance. The fix is independent of game or season.

Six regression tests cover the two reported events, successful stolen
base advancement, caught stealing at home, an error in a nested
credit, and the unchanged older syntax. The complete four-season
validation gate is unchanged; no mismatch is waived.

Prior run: https://github.com/wdjoyner/baseball-analysis/actions/runs/52960504410 .
M1.1 is not accepted until the new run passes all seven jobs.
