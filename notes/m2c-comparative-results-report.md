# M2c — Results, 2023–2026

## Reproducibility

Successful [run 52976103224](https://github.com/wdjoyner/baseball-analysis/actions/runs/52976103224),
code revision `986230de882376ebddc4e70bbc5aaca3c85daf71`.
All 38 regression tests and all four complete-season validation pipelines passed.
The [artifact](https://github.com/wdjoyner/baseball-analysis/actions/runs/52976103224/artifacts/18334383545)
contains the game-state cluster data, source hashes, six comparison CSVs and
M1/M2b validation outputs. The numerical manifest is preserved in
[m2c-2023-2026-results.json](m2c-2023-2026-results.json).

Population: 9,718 regular-season games, 758,762 non-NP events, 9,936
error-containing events. A multiple-error event counts once.
All displayed intervals are pointwise 95% game-clustered normal intervals
under the assumptions in M2C-COMPARATIVE-ANALYSIS.md.

## The historical questions

The original Uniformity Hypothesis (pp.29–30) says that empty bases occur
more than twice as frequently as a lone runner on first, with outs pooled.
It is supported in all four observed seasons. The pooled exposure ratio
is 2.75750 (95% interval 2.73967–2.77534). This is a frequency statement
and is not the hypothesis of equal conditional error risks.

| Season | Exposure ratio | Empty-base error % | Lone-first error % |
|---|---:|---:|---:|
| 2023 | 2.749 | 0.905 | 1.919 |
| 2024 | 2.786 | 0.956 | 1.898 |
| 2025 | 2.774 | 0.871 | 1.856 |
| 2026 | 2.721 | 0.869 | 1.799 |
| Pooled | 2.758 | 0.900 | 1.868 |

The pooled lone-first minus empty-base risk difference is 0.96750
percentage points (95% interval 0.89429–1.04071). The empirical risk
ratio is 2.0748 (descriptive; no ratio interval is claimed).
The highest observed state rate is 177/6463 = 2.739% (one out,
bases loaded); the lowest is 893/104708 = 0.853% (two outs, bases
empty). These are selected observed extrema, not simultaneous
confidence bounds or evidence of a uniquely highest population rate.

## Primary tests

| Null hypothesis | Wald chi-square | df | Raw p | Holm-adjusted p |
|---|---:|---:|---:|---:|
| Equal pooled 24-state risks | 1318.3744 | 23 | 1.777e-264 | 5.331e-264 |
| Equal standardized season risks | 5.6884 | 3 | 0.12780 | 0.25559 |
| Equal additive state contrasts across seasons | 48.0735 | 69 | 0.97404 | 0.97404 |

The state-rate null is strongly rejected. Restriction to batter events
also rejects equal pooled 24-state rates (819.7903, 23 df,
p = 2.257e-158; sensitivity analysis outside the primary family).

Neither the standardized season-rate test nor the additive state
contrast test rejects at 5%. This is compatible with a persistent
state-dependence pattern, but does not establish equivalence or a
time-invariant underlying mechanism. The interaction test is on an
additive risk scale; some rare states have small error counts, and
its high-dimensional Wald approximation merits further scrutiny.

| Season | Crude error % | Standardized error % | Standardized 95% interval |
|---|---:|---:|---:|
| 2023 | 1.3040 | 1.3023 | 1.2517–1.3528 |
| 2024 | 1.3576 | 1.3632 | 1.3097–1.4167 |
| 2025 | 1.2794 | 1.2806 | 1.2301–1.3310 |
| 2026 | 1.2972 | 1.2920 | 1.2429–1.3410 |

The common weights are the pooled pre-play state exposures. The
point estimates are similar to crude estimates; the standardized
year-to-year variation is not significant in the primary omnibus test.

## Scoring association

Using the same pooled state weights, scoring probabilities are
20.417% on error plays versus 8.648% on non-error plays, a difference
of 11.770 percentage points (95% interval 11.320–12.219).
This is an association conditional on the chosen state distribution,
not an estimate of how many runs an error causes. It does not control
for the type or difficulty of the play and other confounders.

## Interpretation and scope

The principal contribution is a quantitative answer to Question 1 in
the original book: conditional error probabilities depend on the
base-out state. It is distinct from the exposure-frequency hypothesis.
The results do not establish priority in the sabermetric literature;
a literature review is needed before making novelty claims. Counts
are finite-season observations; intervals and p-values describe a
hypothetical game sampling process. Within-game dependence is accounted
for, but between-game dependence through teams, series, scorers and
seasons is not. Direct-standardization weights are held fixed. No
claim of causal effect or equivalence is made. M3 may now use these
results to generate publication tables and figures. The original PDF
is unchanged.
