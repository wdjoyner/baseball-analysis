# M2a — Reproduce the 2023 season summaries

## Source and scope

David Joyner, *Error analysis for MLB teams, 2023*, version 2024-11-21,
1347 PDF pages. Source file: `MLB-team-error-analysis-2023_2024-11-21.pdf`.
SHA-256: `a45534f9beb2202c5bd467c813046d7e0ca56dd2a2fdddaebe4c3994e63a1580`.

M2a compares the printed season totals in Chapters 4–33 with the
validated 2023 Retrosheet data. It preserves the original PDF and
distinguishes reported values from recomputed values. It does not
attempt to reproduce the external DER/SDI figures, relative team
rankings, narrative descriptions, or every graph or individual play
in the book. The selected-state tables and layout-dependent extraction
require spot checks against the original rendered pages before publication.

## Statistical definitions

For a designated home club X, group events by defensive side (home
or visitor), not by the offense's side. A visiting-side row pools
all opponents of X at X's home games; it is not X's away-game record.

- N: number of official non-NP play events, including runner-only events.
- M: number of distinct events with at least one charged error.
- C: number of individual charged errors. C >= M.
- R: runs scored on error events, not runs causally attributable to errors.
- Q: number of error events on which at least one run scores.

Report R/M as mean runs per error event and Q/M as the probability
of scoring on an error event. They differ if some events score two or
more runs. A runs/plate-appearance ratio is likewise a mean, not
necessarily a probability. Comparisons must use matching populations
and units (all plays vs error plays, not plays vs plate appearances).

For each pre-play base-out state s, report N_s/N, M_s/M and M_s/N_s.
The last is the empirical conditional error probability. Bayes'
formula relates all three. This enables a later test of state
dependence that controls for exposure. Empty denominators yield blank
rather than zero. The Uniformity Hypothesis in section 2.1.4 concerns
the relative frequencies of empty bases and a lone runner on first;
the state-adjusted error rates provide a way to investigate whether
a simple equal-risk model explains the observed error frequencies.
Neither hypothesis is asserted to hold.

The original source sometimes uses first textual E credit rather
than all official error credits, and its state-counting routines
use post-play states. These are diagnostic distinctions, not
automatic explanations for every discrepancy.

## Printed baseline

Examples directly observed in the source text:

- Arizona, p.76: visitors 36 error plays / 12 runs, home 23 / 5.
- Baltimore, p.148: visitors 32 / 11, home 31 / 13. The printed
  position subtotals are 32 and 30, not 32 and 31.
- Kansas City, pp.556–557: visitors 45 / 9, home 36 / 4. Its
  occupancy table explicitly uses ht, vt rather than vt, ht.
- Dodgers, p.636: visitors 47 / 19, home 40 / 10.

These are historical printed values, not certified current counts.

## Run and inspect

Use the M1 commands in M1-VALIDATION.md to produce results/2023
with the game-log cross-check. Install Poppler (macOS: brew install
poppler; Ubuntu: sudo apt install poppler-utils). Then:

    python3 -m unittest discover -s tests -p 'test_m2a_reproduction.py' -v
    python3 reproduce_2023.py MLB-team-error-analysis-2023_2024-11-21.pdf results/2023 audit

The separate M2a Actions workflow runs this pipeline and uploads:
- `published_comparison.csv`: one row per identifiable printed
  cell, with old/current/alternative counts and differences.
- `team_rates.csv`: home-club/defensive-side counts and the two
  error-to-run measures.
- `state_rates.csv`: all 24 states, conditional and marginal rates.
- `club_errors_all_games.csv`: actual fielding club totals, home
  and away combined.
- `audit.json`: source and input-manifest hashes, comparison counts,
  extraction warnings.
- M1 validation records and the underlying 2023 export.

The alternative column is the individual charged error count for
error-event and state comparisons; for positions it is the first
textual error credit per event (a legacy diagnostic). It is blank
for runs. Omitted printed states are not interpreted as zero.
Printed differences are not test failures: the purpose is to discover
and classify them. Missing or ambiguous tables are logged separately.
Before publication review all mismatches and extraction warnings;
not all source claims are covered by the automatic comparison.
The audit is a first reconciliation pass, not a certified reproduction
of every table in the book.
