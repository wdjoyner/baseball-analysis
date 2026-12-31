# M4b results — 2023–2026

Successful [workflow run 52988613504](https://github.com/wdjoyner/baseball-analysis/actions/runs/52988613504),
source commit 82fb6a86de616ee8b28632407e61266dc1e0d307.
All 52 regression tests and four-season validations passed. The full
[artifact](https://github.com/wdjoyner/baseball-analysis/actions/runs/52988613504/artifacts/18339507488)
includes transition records, input provenance and all output tables.
See m4b-2023-2026-results.json for the permanent summary.

## Occupancy and composition

The all-event population agrees with M2c: 9,718 games, 758,762
events, 9,936 error plays. For the defined contact-event population
(including home runs and foul outs), the pooled error rates are:

| Outs | Empty (%) | Any runner (%) | Lone first (%) |
|---|---:|---:|---:|
| 0 | 1.270 | 2.316 | 2.140 |
| 1 | 1.268 | 2.385 | 2.062 |
| 2 | 1.198 | 1.689 | 1.484 |

All three contrasts have the same direction, although the two-out
contrast is smaller. These are descriptive estimates. The pooled
all-event lone-first minus empty-base risk difference is 0.967501
percentage points. The symmetric decomposition gives +5.634428
percentage points for composition and -4.666927 for within-type
differences, with zero exclusive-support contribution. These large
opposing terms are NOT fractions of a causal explanation. Non-batter
events in the empty-base state are a very unusual, error-enriched
population (for example, foul errors); non-batter events with runners
include routine baserunning events. The broad classification is not
a set of comparable defensive opportunities. In particular, the
negative aggregate within-type term does not imply runners protect
against fielding errors. A different choice of event partition may
produce a different decomposition. The detailed type-state and
decomposition tables support further inspection.

The Mantel–Haenszel risk ratio for lone first versus empty, stratified
by year, out count and observed type, is 1.484737 (60 supported
strata, 12 unsupported). The crude risk ratio is approximately 2.075.
The MH estimator is a different weighted summary, not the symmetric
decomposition or a direct measure of the proportion explained.
The outcome-dependent classification and common-support selection
are limitations; no adjusted interval is claimed. A fitted binary
regression model has not been implemented.

## Dependence sensitivity

All intervals below are pointwise approximate normal intervals
on the risk-difference scale, in percentage points.

| Covariance | Clusters | Estimate | 95% interval |
|---|---:|---:|---:|
| Game | 9718 | 0.9675 | 0.8943–1.0407 |
| Schedule block proxy | 3248 | 0.9675 | 0.8943–1.0407 |
| Shared franchise | 30 | 0.9675 | 0.8515–1.0835 |

Leaving out each franchise in turn gives 0.9449–0.9952 pp.
The point estimate and sign are robust in these specified
diagnostics; the dyadic covariance uses relatively few franchises
and is not guaranteed to be well calibrated. This analysis does
not re-estimate the high-dimensional M2c interaction test.

## Run expectancy

Eligible: 747,067 plays, 9,729 error plays in completed regulation
half-innings. Excluded: 11,695 plays (9,907 extra innings and 1,788
incomplete regulation). Both labels use the same observed
run-expectancy surface fitted on the eligible population.

| Base configuration | 0 outs | 1 out | 2 outs |
|---|---:|---:|---:|
| Empty | 0.497 | 0.265 | 0.102 |
| First | 0.890 | 0.527 | 0.232 |
| Second | 1.153 | 0.677 | 0.320 |
| First + second | 1.526 | 0.934 | 0.458 |
| Third | 1.406 | 0.948 | 0.360 |
| First + third | 1.842 | 1.196 | 0.507 |
| Second + third | 1.993 | 1.383 | 0.553 |
| Loaded | 2.393 | 1.612 | 0.775 |

| Event class | Plays | Runs on play | Mean immediate runs | Mean realized RE24 |
|---|---:|---:|---:|---:|
| Non-error | 737338 | 80931 | 0.109761 | -0.007876 |
| Error | 9729 | 3171 | 0.325933 | 0.554918 |

The error-labelled plays have a positive mean realized transition
value of about 0.555 runs. Their mean change in future expectancy
alone is about 0.229 runs. The sum of their realized values is
5398.79 runs on this empirical scale, NOT a total of runs caused by
errors or an official unearned-run total. An average of about
0.555 is not a counterfactual loss to the defense. In particular,
the error label and the outcome of the play are not independently
assigned.

## Observed versus fitted Markov expectancy

The initial full run passed season extraction and validation but
failed an incorrectly specified exact equality between empirical
state-visit expectancy and a fitted memoryless Bellman expectation.
The failure was investigated rather than suppressed: this equality
is not a mathematical identity, because conditioning on the preceding
transition can change the distribution of subsequent runs.

The corrected code checks exact suffix conservation and solves
the fitted Markov system separately; a regression test explicitly
constructs a non-Markov example. The fitted Bellman residual
passes the numerical tolerance in each season and pooled. In the
pooled data the maximum absolute difference between the observed
and fitted state surfaces is about 0.05375 runs (bases loaded,
zero outs). The largest absolute observed Bellman residual is
about 0.03942 runs per play. The differences are descriptive
in-sample diagnostics, not hypothesis tests of a Markov property.
An independent set of games and a richer state description would
be needed for a predictive assessment.

For example, reaching first on an error with no outs and bases
empty, with no runs scoring, has value 0.890 - 0.497 = 0.393
runs on the observed pooled surface. A clean single with the same
state change has the same value: RE24 prices the transition, not
the cause. An out that leaves the bases empty would instead have
value 0.265 - 0.497 = -0.232. The difference between those two
hypothetical transitions is about 0.625 runs, not an estimate
of the counterfactual outcome for a particular error.

## Editorial decisions

Integrate a run-expectancy/weighted-digraph subsection and the
occupancy and dependence summaries into the revised book in M4d.
The first run's failed Bellman assumption, its correction, the
large cancelling composition terms, the definition of contact
events and all inference caveats should remain explicit. The
current M3 chapter and its original numerical results are unchanged.
