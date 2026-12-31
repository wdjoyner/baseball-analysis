# M4c — Design of the revised book

Status: proposed editorial blueprint, for editor approval; not a completed
manuscript. Baseline: PR #10 merged, main d0ac4744b2019ad141d79a99e397be07aa5f9412.
The original PDF and all M0–M4b implementations remain unchanged.

## Working title and audience

**The Mathematics of Baseball Errors**
*Statistical Analysis, Run Expectancy and State Transition Graphs*
Second edition; MLB regular seasons 2023–2026.

David Joyner is the original author and project editor. The title,
final byline, AI assistance statement and referee acknowledgments are
subject to editorial approval. Do not infer or assign coauthorship.

Target readers: baseball fans with high-school mathematics, undergraduate
mathematics/statistics students, and sabermetric researchers. Each mathematical
chapter starts with a baseball example and elementary explanation, introduces
notation before using it, and then develops the formal argument. Advanced
proofs may be separated as clearly labeled propositions or technical sections.
The prose should be readable without running the software.

## Publication architecture

1. Main research volume, provisionally 55–80 pages (planning estimate,
   not a page limit or completed typeset count). A readable introduction,
   two substantive mathematical chapters, comparisons and reproducibility.
2. Standalone team reference supplement: build upon the 126-page M3
   revised supplement, with four annual actual-defending-club tables and
   120 club-season designated-home-game pages. Keep both populations
   separate. Add clear headings and a navigable index. The main volume
   should not duplicate the complete supplement.
3. Machine-readable evidence: retain the validated M1 error ledger,
   M2 season/state/position summaries and M4b transition records and
   manifests. Provide instructions for retrieving or rebuilding these;
   workflow artifacts may expire. The original 2023 PDF is preserved
   verbatim as a historical reference.

The main volume should use the book class, restrained booktabs tables,
TikZ diagrams, PGFPlots charts, consistent numeric precision and hyperlinks.
The validated tables are generated, not manually copied. Use a common
state ordering by occupied-base bitmask and out count, with human-readable
labels. Any cross-edition differences in historical statistics must be
explicitly attributed to definitions, extraction or verified source
differences, never silently corrected.

## Proposed table of contents and chapter specifications

### 1. Introduction and research questions

Adapt the original preface (pp.17–18). Begin with why errors matter to fans,
and the distinction between an error count, an error-containing event,
a run scoring on that event, and a run-expectancy change.
State the research questions in plain language:
- How often do game configurations occur?
- Is error risk conditional on the configuration?
- Is that association stable across recent seasons and event populations?
- How can an error-labelled transition be valued in runs?
- How much information is lost when a game is represented by 24 states?

Give the scope (regular seasons 2023–2026), historical perspective, reading
paths, and a short summary of the principal results. Separate observed
associations from causal questions. Acknowledge Retrosheet and the original
edition. Use the M4a related-work insert selectively here and in Chapters 4–5;
do not duplicate the same literature discussion in each chapter.

### 2. Game states and Retrosheet

Rework original Chapter 2, especially §§2.1.3, 2.2 and 2.3.
- Define full state (outs, first, second, third, inning, visitor runs,
  home runs, batting side), and its projection onto four base-out
  coordinates. Explicitly distinguish pre-play and post-play conventions.
- Show a TikZ diamond and the 24-state array. Define state index
  8*outs + b1 + 2*b2 + 4*b3 for the M4b data; use tuples in exposition.
- Introduce the id, info, start, play, sub and data records, and distinguish
  NP records from the analytical event population.
- Retain a short worked Retrosheet game excerpt (prefer the original Orioles
  2023 home-opener example, after revalidation). Put the longer record
  walkthrough in Appendix B or link the data rather than reprinting it.
- Include the original foul-error example (SEA at BAL, 2023-06-23,
  Gunnar Henderson, FLE7), only after confirming its exact record and
  state against the validated data. It illustrates a self-loop and why
  base-out state is not a full pitch-count state.
- Explain third-out termination versus next-half-inning reset, unusual
  batting order (htbf), and extra-inning automatic runners.
- Discuss the original conservation-of-runners idea with correct
  pre/post indexing and restrictions: no reset, completed batter
  event indicator, outs, occupied bases and scored runs; handle abandoned
  runners/third out and non-batter records explicitly rather than
  extending a simple conservation equation to every record.

Move the original generalized Markov-chain and weighted-graph discussion
to Chapter 5. Correct the old footnote calling a transition matrix doubly
stochastic: a row-stochastic matrix need not be column-stochastic. Do not
repeat the original claim that state transitions identify singles,
doubles or triples uniquely; walks, errors and runner events may share
transitions. Cite Retrosheet and Chadwick documentation.

### 3. Measuring defensive performance

Rework original Chapter 3 (pp.67–74). Define official scoring and ordinary
effort, primary reach-on-error, position credits, DER and its exact
operational formula. Explain range and opportunity, UZR/SDI as historical
context (verify definitions/current availability before final publication),
and Statcast Outs Above Average and Fielding Run Value as complementary
metrics. No new UZR/SDI/OAA values are claimed or generated. Use M4a's
published research on scorer effects and defensive valuation.
Distinguish:
- actual fielding club home/away counts;
- designated home games and opposing visiting defenses;
- pooled league rates vs unweighted across-club averages;
- number of fielding errors vs error-containing plays;
- proportion of error plays with scoring vs mean runs per error play.

### 4. The Mathematical Statistics of Fielding Errors

Base: referee-revised publication/statistics-body.tex (M3).
Integrate M4a published literature and M4b results without losing
Neon's corrections. Proposed sections:
1. Exposure, error-event distribution and conditional risk (Bayes).
2. Original Uniformity Hypothesis, empty bases vs lone first.
3. The 24 conditional risks (heatmap and counts).
4. Game-clustered covariance, contrasts, Wald tests and Holm adjustment.
5. Direct standardization and additive cross-season contrasts.
6. Contact-event and modern Ruane-style comparisons, with exact
   classification and denominator limitations.
7. Symmetric decomposition by event type, including the unusually
   error-enriched non-batter category with empty bases. Show the large
   cancelling terms (+5.634 and -4.667 pp, net +0.968 pp), not a
   misleading percentage "explained". Define the MH ratio separately.
8. Dependence sensitivity (games, consecutive-date same-pair/park
   schedule blocks, shared franchises, leave-one-franchise-out).
9. Immediate scoring association and its limitations; transition
   values deferred to Chapter 5.

Retain the M3 confidence interval and primary null definitions.
Describe nominal tiny p-values with caution, and failure to reject as
not proof of invariance. Do not claim an exact historical Ruane replication,
a fitted binary regression, or high-dimensional dyadic inference; those
were not implemented. Figures: M3 state heatmap, risk and standardized
trends; add contact comparison and dependence interval plot. Include a
small decomposition table (and optional type-wise figure) with signed units.
The published literature already established situational error patterns:
no discovery-priority claim.

### 5. Run Expectancy, Digraphs and Markov Chains

This is the second dedicated mathematical chapter and the main extension
of the original §§2.1 and 2.4. Use M4b and the accompanying mathematical
note m4c-markov-note.tex. Proposed sections:
1. Why immediate scoring is insufficient: two no-run transitions
   with different future opportunities.
2. A directed multigraph on 24 transient states and terminal state
   partial; edges labelled error/non-error with counts and rewards.
   Illustrate parallel labelled edges, self-loops, and absorption.
3. Empirical run expectancy R: sample mean of runs on and after
   an event, for completed regulation half-innings only. Include
   the 8x3 observed table/heatmap; explicitly state exclusions.
4. RE24 as a graph potential difference plus reward; telescoping
   over a completed half-inning; examples with zero immediate runs.
   Include mean realized error and non-error edge values. No causal
   or unearned-run attribution.
5. Fitted absorbing Markov model: transient submatrix P, reward b,
   full row-stochastic transition matrix, fundamental matrix
   (I-P)^(-1), and M=(I-P)^(-1)b. Give a proof of absorption for
   the observed finite graph, using each visited state's observed
   path to the terminal state.
6. A graph-flow identity: for a population with common initial
   state and completed paths, the fitted initial expectancy equals
   total runs divided by the number of paths, even if the observed
   process is not Markov. Verify with the independent M4c audit.
7. The limits of the Markov approximation: R versus M, empirical
   residual b+PR-R, exact suffix conservation versus the model
   equation. Include the maximum observed/fitted gap, plus the
   same-origin/same-successor arrival-label example below. This is
   descriptive evidence of different conditional sample means,
   not a calibrated test of memory or causation.
8. Discussion: possible additional state variables, including
   batting order, batter/pitcher, inning, count and history. More
   variables can make estimation sparse. Out-of-sample comparisons
   and game-cluster intervals are future research, not prerequisites
   for publishing the present in-sample diagnostic.

Illustrations: a labeled subgraph with parallel transitions from
empty to first, a heatmap of R, a signed heatmap or table of M-R,
and a before/after RE24 example. Plot or table the small arrival-label
comparison using the exact validated event query, not an illustrative
hypothetical count. All quantities should be generated in M4d.

### 6. Comparative analysis of MLB teams

Condense the original 30 team chapters (Chapters 4–33) into a league
comparison and reader's guide to the companion supplement. Include
four actual-club annual summaries (potentially in supplement only
if the main volume gets unwieldy), errors/position distributions,
home-away splits and clearly defined DER/error-risk rankings.
Use Baltimore as a worked example, with a second team if instructive.
Every statement about a particular club or game must be checked
against the generated tables/ledger. No ranking solely by "runs
caused by errors." Retain Retrosheet season team codes, including
OAK/ATH, and identify franchise continuity separately when pooling.
Keep annual club-season details in the supplement, not 120 separate
main-volume chapters.

### 7. Computational methods and reproducibility

Describe the Python state engine, external Chadwick tools, Retrosheet
data and game-log validation. A pipeline diagram should make clear
which comparisons are independent and which share the underlying
Retrosheet scoring source. Include the local command sequence and
artifact provenance, data release dates/hashes, exact estimands,
rounding rules, and how to add another modern season. Cite source
code and validated release artifacts, and explain artifact expiration.
No claim of a wholly pure-Python pipeline without Chadwick.

### Appendices

A: glossary of baseball and mathematical notation, abbreviations, state
   index and data schema, distinction between percentages and percentage
   points; optional elementary worked conditional-probability example.
B: validated Retrosheet event examples and a short state trace. Full
   game records and event-level data remain accessible in the repository
   workflow outputs; do not reproduce thousands of narrative paragraphs.
C: historical 2023 reconciliation, including 1,567 compared cells, 251
   differing cells, the exact table/ledger/matched/residual decomposition,
   extra-inning attribution issue and limitations of the historical
   archive. Preserve the original book and avoid claiming every discrepancy
   has a uniquely identified historical cause.

## Source-to-chapter crosswalk

Original PDF title: Error analysis for MLB teams, 2023, version 2024-11-21.
Source SHA-256 a45534f9beb2202c5bd467c813046d7e0ca56dd2a2fdddaebe4c3994e63a1580.
The actual original contents and opening sections were consulted via
the archived M2a pdftotext extraction (workflow job 163989428762).
This is a content plan, not a full audit of every page or a reproduction
of all prior figures.

| Original material | Proposed destination | Treatment |
|---|---|---|
| Ch.1 preface, pp.17–18 | New Ch.1 | Rewrite goals and provenance |
| Ch.2 §§2.1.1–2.1.3 | New Chs.2,5 | Retain state concept; correct stochastic matrix and reset issues |
| Ch.2 §2.1.4, state frequencies | New Ch.4 | Distinguish exposure from risk; replace tables |
| Ch.2 §§2.2–2.3 | New Ch.2 and App.B | Condense, revalidate examples |
| Ch.2 §2.4, transition frequencies/BAL graphs | New Ch.5 | Replace with labelled transition graph and explicit populations |
| Ch.3 defensive metrics | New Ch.3 | Definitions and context, validated DER |
| Chs.4–33, season totals/positions/states | Ch.6 and companion supplement | Regenerate all 120 club-season sets |
| Chs.4–33, interesting errors and game-by-game paragraphs | Selected validated examples and machine-readable ledger | Preserve old PDF, no mass generated narrative |
| Historical rankings | Ch.6 and supplement | Recompute with stated populations and measures |

## Small independent design-stage data check

Using the successful M4b artifact (run 52988613504, artifact
18339507488), independently stream the four extracted events.csv files,
verify their SHA-256 hashes against the M4b input manifests, filter
re_eligible=1, and check the initial and terminal states of every
half-inning. This gives 170,137 completed regulation half-innings,
747,067 events and 84,102 runs. Thus 84,102/170,137 = 0.494319283871...
is exactly the fitted initial-state expectancy to numerical precision.
The observed state-visit average R(0)=0.496718497577... is different.
See the accompanying audit script and JSON for exact counts.

For the arrival-label example, select consecutive events in the same
eligible half-inning where the preceding event starts in state 0
(no outs, bases empty) and ends in state 1 (no outs, first occupied).
Require the next event to start in state 1 and count all runs on and
after that next event. All these preceding transitions score zero
runs in the inspected population. Partition by whether the preceding
event contains an official error. This compares the same origin and
successor, not a comparison of all singles against all errors.

| Season | Error arrivals | Future runs | Non-error arrivals | Future runs |
|---|---:|---:|---:|---:|
| 2023 | 293 | 279 | 10252 | 9204 |
| 2024 | 298 | 283 | 9947 | 8787 |
| 2025 | 270 | 303 | 10036 | 8783 |
| 2026 | 251 | 224 | 10255 | 9062 |
| Pooled | 1112 | 1089 | 40490 | 35836 |

Pooled observed mean future runs: 0.97931655 after error-labelled
arrival and 0.88505804 after non-error arrival. The difference is
0.09425851 runs. These are post-arrival sample means, without causal
or inferential claims; the events are not independent, the game
environment may differ, and restricting to completed regulation
half-innings is a selection condition. The comparison is exploratory
and should not be treated as a prospective test of the Markov
property. It is suitable as a motivating example and an explicitly
labelled design-stage diagnostic, not a replacement for M4b.
A future predictive study could use 2023–2025 training, 2026 held-out
evaluation with a predeclared model/score, and game/series-level
uncertainty; since 2026 has already been examined this is a retrospective
holdout, not a fresh prospective test.

## M4d manuscript implementation contract

- Create a modular master book, chapter files, a single shared
  bibliography and glossary, and a distinct supplement wrapper.
  Retain the working M3 wrappers for regression.
- Use the validated M2c and M4b artifacts (or regenerated equivalents),
  verify source hashes and cross-milestone totals, generate TeX fragments
  for all tables/plots/prose statistics. The new run-expectancy and
  flow/arrival diagnostics must be regenerated from the data, not
  hard-coded. The M4c audit provides a reference calculation.
- Integrate M4a's published citations, not the restricted preliminary
  draft. Verify metadata and quotations before final release.
- Verify all 30 clubs for each of four seasons, 24 states, populations,
  probability denominators, RE24 algebra, and numerical consistency.
  Keep the original PDF immutable.
- Compile both main volume and supplement with resolved references and
  citations, no overfull boxes; inspect rendered pages, figures, tables
  and hyperlinks. Preserve source ZIP, generated data hashes, PDFs and
  reproducible build logs. Page counts are outcomes, not gates.
- M4e: independent mathematical/computational and editorial refereeing,
  particularly the Markov distinction, flow proof, descriptive arrival
  example, M4b decomposition caveats, and literature attribution.

No new regression model or inferential history-dependence test is
implemented in M4c. The design-stage audit is separate from the validated
M4b computations. The editor should approve the title, overall structure,
main/supplement split and attribution before the manuscript is assembled.
