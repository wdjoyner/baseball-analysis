# M2b — Season statistical database

## Scope

The corrected M1/M2a pipeline now supports consistent season statistics for
2023–2026 and additional modern regular seasons supplied by the user. It
does not change the original book or its historical reconciliation. The
program is standard-library Python with Chadwick executables as the data
extraction dependency.

The output has three distinct scopes:

- **home_club**: all games designated as home games for the named club;
  visitor rows pool the opposing defenses in those games. This is the
  population used by the original book, not a physical stadium grouping.
- **fielding_club**: the actual defending club; home and visitor rows are
  that club's home and away defense.
- **league**: all MLB games; every defensive event appears once in the
  all-side league row.

Each scope has home, visitor and all rows. Counts are additive over
defensive sides, except the number of games (a distinct ID count). Never
sum across scopes or add an all row to its component rows. Retrosheet
team codes are retained as supplied; for example OAK and ATH are not
automatically combined into a franchise history.

## Measures and denominators

For every stratum, the output includes plays, error plays, charged
errors, actual runs on error plays, scoring error plays, all actual runs,
and all scoring plays. The definitions from M2a remain unchanged.
Errors per game uses the number of designated games represented, not
a fixed 81 or 162. Mean runs per error play and the proportion of error
plays that score are distinct. The corresponding scoring probability
for all plays has the same event population as denominator.

For each of the 24 pre-play base-out states, report its share of all
plays, its share of error plays, and P(error play | state).
Position counts include all individual credits, including multiple
credits on one event; position shares are not position-specific risks
because individual fielding opportunities are not measured here.

DER follows the equation in section 3.2 of the original book:

    D = PA - BB - SO - HBP - HR
    DER = 1 - (H + ROE - HR) / D

The counts refer to the opposing offense (events faced by the defense).
PA uses Chadwick's batter-event flag, hits/home runs the hit-value
field, BB includes intentional walks, SO and HBP use primary event
codes, and ROE is the primary error event code 18. Errors on hits,
runner-only plays, foul errors and interference are not ROE under this
definition. The equation as printed includes interference in PA.
These are explicit operational choices, so DER need not exactly
equal Baseball-Reference's implementation. D is exposed, along with
all its components. This is a batter-out proxy, not a count of all
fielder putouts. Zero denominators produce empty cells, not zero.

Rankings use actual fielding clubs over the full season, with
competition ranking (ties receive the same rank). Lower error counts
and error-play rates are better; higher DER is better. League statistics
give the unweighted mean and population standard deviation across all
30 teams. The league row itself gives a pooled, exposure-weighted rate,
which need not equal the mean of team rates.

## Validation

The workflow first runs the M1 play-by-play parity gate and the
game-log-validated export for each season. M2b independently aggregates
a second Chadwick event extraction and checks:

- exact error-event IDs, state, clubs, runs and position-credit multiset
  against M1, plus every M1 home-club/side aggregate and position/state row;
- score, charged errors and batting components per game against
  the Retrosheet game log (PA reconstructed from AB, BB, HBP, SH, SF and
  interference);
- actual club/side game coverage and error totals against game logs;
- conservation of all event counts across states and club scopes,
  and conservation of individual errors across positions;
- SHA-256 input hashes from the M1 manifest and hashes of generated tables.

ROE is derived from event classification, not independently supplied by
the traditional game log. The reference is Retrosheet, not a third-party
scoring authority. Chadwick is built from upstream; exact reproduction
requires the recorded commit and source archive hashes.

## Reproduce locally

Install Python and Chadwick as in REFRESH.md. For each year, first
download and unpack the Retrosheet event and game-log archives as
described in M1-VALIDATION.md. Then run (example year 2026):

    python3 tests/check_against_chadwick.py 2026 data/2026/events
    python3 export_errors.py 2026 data/2026/events results/2026 --gamelog data/2026/gamelogs/GL2026.TXT
    python3 season_stats.py season 2026 data/2026/events data/2026/gamelogs/GL2026.TXT results/2026 statistics/2026

Repeat with other years and combine the verified season outputs:

    python3 season_stats.py combine database statistics/2023 statistics/2024 statistics/2025 statistics/2026

Use the actual case-sensitive game-log filename on your system and fresh
output directories. GitHub Actions can also run this end-to-end; the
manual workflow accepts a space-separated list of years.

## Tables

| File | Contents |
|---|---|
| summary.csv | Games, counts, scoring measures, DER and error rates by scope and side |
| states.csv | All 24 states per stratum, including exposures and conditional error probabilities |
| positions.csv | Individual error credits and shares by position |
| rankings.csv | Actual-club rankings and signed standardized scores |
| league_statistics.csv | Mean, population SD, minimum and maximum across clubs |
| manifest.json | Validation scope, hashes and totals |

Each season produces 183 summary strata (90 home-club, 90 fielding-club,
3 league), 4,392 state rows, 1,830 position rows, 90 ranking rows and
three league-statistic rows. The combined database is a set of tidy CSV
tables with season as the first column, not a SQL server. The workflow
artifact also includes M1 error details and validation logs.

## Acceptance

All regression tests and all requested seasons must pass the M1 and
M2b validation gates. No inferential conclusions about changes over
time or the Uniformity Hypothesis are asserted here; those belong to
M2c. No changes to the historical PDF or legacy SageMath code.
