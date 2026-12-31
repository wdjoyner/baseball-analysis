# M2c — Comparative statistical analysis of MLB errors

## Research questions and populations

The original book, pp. 29–30, states the Uniformity Hypothesis as an
exposure claim: empty bases occur more than twice as often as a lone
runner on first. Question 1 then separately asks about the distribution
of errors. We operationalize this second question as equality of
P(error play | pre-play base-out state), not equality of raw counts.
The data are the regular-season non-NP events in the M1/M2b validated
2023–2026 releases. A play containing two errors counts once.

Three primary Wald tests (chosen before inspection of these results):
1. equality of the 24 pooled conditional error probabilities;
2. equality of season error probabilities after direct standardization
   to a common base-out distribution;
3. equality across seasons of the 23 additive state contrasts against
   the reference state (0 outs, bases empty). This tests stability on
   the risk-difference scale, allowing an additive season effect.

Holm adjustment controls the familywise error rate across these three
tests under the stated asymptotic sampling model. This is an exploratory
analysis of an already observed historical dataset, not a preregistered
prospective confirmatory study.

Additional descriptive estimates: empty/lone-first exposure ratio
(all outs pooled), separate error probabilities and their paired
risk difference; state-level probabilities and PA-only sensitivity;
and state-standardized scoring probabilities on error versus non-error
plays. PA-only means error-containing batter events divided by batter
events, not all errors divided by PA. It excludes runner-only and
other non-batter events. No causal effect is claimed.

## Game-cluster inference

For game g and state s let N_gs count plays and E_gs count error plays.
For each state, p_s = sum_g E_gs / sum_g N_gs. The estimated
game influence contribution is

    u_gs = (E_gs - p_s N_gs) / sum_g N_gs.

The covariance estimator is V = G/(G-1) sum_g u_g u_g^T, allowing
arbitrary within-game covariance. For a fixed contrast w,
the estimate is w^T p, variance w^T V w.
For a full-rank vector of differences d and its covariance V_d,
the Wald statistic is d^T V_d^{-1} d, compared asymptotically to a
chi-square distribution with dimension(d) degrees of freedom.
The implementation uses a Cholesky solve and an integer-df
chi-square survival recurrence; singular covariance raises an error,
rather than silently dropping degrees of freedom.

For season comparisons, the common weights w_s are the pooled
2023–2026 play shares. The standardized risk is sum_s w_s p_ys.
Weights are treated as fixed at their observed values; uncertainty
is conditional on the common target distribution. Independent season
covariance blocks and game-cluster sandwich estimates yield the
cross-season Wald tests. The exposure ratio and the two empty/first
risk estimates use scalar ratio influence formulas; the risk
difference uses the covariance of the two estimates within games.

The standardized scoring comparison estimates a common-weighted
difference in P(run scores | error play, state) and
P(run scores | non-error play, state); covariance is retained between
these estimators. It does not adjust for batted-ball difficulty,
pitching, runner speed, fielder identity or other confounders.
Runs on error plays are not necessarily caused by errors.

Reported intervals are pointwise 95% normal-approximation intervals
on the probability or ratio scale, not simultaneous intervals.
They are deliberately not clipped. Small state samples may give
unreliable normal intervals; counts are provided for scrutiny.
The PA sensitivity and exploratory comparisons are not additional
primary tests. Failure to reject does not establish equivalence or
stability. The games are treated as independent sampling clusters
for approximate inference to a hypothetical comparable game process.
Repeated teams, series, shared scoring conventions and season-level
changes may create additional dependence; the intervals are not
design-based uncertainty about the known finite-season totals.
A future study could use multiway team clustering or series blocks.

## Validation and reproducibility

The workflow reruns M1 and M2b for each year, then independently
extracts game-by-state sufficient statistics using the same documented
Chadwick fields. It verifies input hashes, unique event IDs, exact
error-event identity/credits/runs/states against M1, every game score
and error total against the game log, and every league-side state
aggregate (all M2b core metrics) against M2b. Cluster files are hashed
and their game/play/error totals are rechecked at analysis time.
The extraction uses no player identifiers in its outputs.

From the repository root (after obtaining the data and running M1/M2b):

    python3 comparative_stats.py extract 2026 data/2026/events data/2026/gamelogs/GL2026.TXT results/2026 statistics/2026 clusters/2026

Repeat for each year, then:

    python3 comparative_stats.py analyze comparisons clusters/2023 clusters/2024 clusters/2025 clusters/2026
    python3 -m unittest discover -s tests -p 'test_*.py' -v

Use new output directories and the actual game-log filename. The
workflow also supports a user-selected set of distinct modern seasons.
At least two seasons and positive denominators in every state are
required. The implementation uses only standard-library Python and
Chadwick; no SageMath or statistical packages.

## Outputs

- primary_tests.csv: three Wald tests, degrees of freedom, raw and Holm p.
- state_rates.csv: all 24 state counts, rates and game-cluster intervals,
  per season and pooled; PA-only sensitivity counts and estimates.
- standardized_rates.csv: crude and common-state-weighted season rates.
- empty_vs_first.csv: original exposure claim and conditional error risk.
- scoring_association.csv: state-standardized scoring associations.
- state_weights.csv: common reference distribution.
- manifest.json: summary, input provenance and output hashes.

No changes to the original book, the historical audit, or the
validated season definitions. M3 will turn these tables into LaTeX
and figures after review of the statistical results.
