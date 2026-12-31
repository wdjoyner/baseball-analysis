# M4a — Literature review: fielding errors and base-out states

Date: 2026-12-31. Scope: targeted literature review for the revised book,
not a systematic review or a claim of exhaustive bibliographic coverage.
Baseline: M2c and the referee-revised M3 chapter (PR #8, merged).

## Executive findings

The state-dependence observation has direct prior art. In particular,
Tom Ruane (2005) studies reach-on-error outcomes by all 24 base-out
states, with separate treatment of groundouts, flyouts and strikeouts.
A preliminary Hakes–Sauer draft (2002) likewise studies batted-ball
error rates by occupancy and outs. We should not claim priority for
discovering state dependence, or for tabulating all 24 states.

The defensible contribution is a reproducible modern update with a
different, explicit outcome (any officially charged error on a
Retrosheet non-NP event), complete 2023–2026 data, game-clustered
inference, common-exposure standardization, and explicit additive
cross-season contrasts. We have not established that this particular
combination is unique in the literature. Results from different
denominators must not be presented as direct historical trends.

## Search and evidence boundaries

Searches combined "baseball fielding errors", "base-out state",
"runners on base", "outs", "reach on error", "official scorer bias",
"defensive efficiency", "run expectancy", and "cluster robust inference".
Follow-up searches used author names, titles and DOIs. Sources were
prioritized by direct relevance, primary publication and accessibility.
The search covered publicly indexed scholarly and SABR sources,
official MLB and Retrosheet documentation, and methodological literature.
It did not exhaust subscription databases or verify every cited work.
Ruane's article text, the Hakes–Sauer preliminary text, and the Kahan
publisher text were inspected; for several other studies the publisher
or institutional abstract is the basis of the annotation, as marked.
Bibliographic links below identify the exact sources consulted.

## 1. Direct antecedents

### Ruane (2005), published SABR article — primary comparison

Tom Ruane, "Do Some Batters Reach on Errors More Than Others?"
Baseball Research Journal 34 (2005).
https://sabr.org/journal/article/do-some-batters-reach-on-errors-more-than-others/

The section "Do Men on and the Number of Outs Affect Error Rates?"
distinguishes all 24 situations and partitions out-type events into
groundouts, flyouts and strikeouts. The author reports variation in both
the composition of those events and their error rates. His reach-on-error
definition deliberately includes some events not officially classified as
errors; the state analysis excludes sacrifice bunts and failed fielder's
choices. The author's fuller Retrosheet version explicitly identifies the
1960–2004 study interval and acknowledges incomplete historical coverage;
it includes both the original and restricted 24-state tables:
https://www.retrosheet.org/Research/RuaneT/error_art.htm
The restricted table excludes sacrifice hits and unsuccessful choices
without an error; its remaining groundout rate variation is substantial.
The exact event classification would still need reconstruction for a
strict replication.

This is the closest published antecedent. It is not an analysis of
our all-event charged-error indicator. Our batter-event sensitivity
still includes hits, walks and other completed batter events, and is
not Ruane's out-type denominator. A useful extension is to define his
comparison population transparently, reproduce the selection rules
on modern data, and report the differences in outcome coding.

### Hakes and Sauer (2002), preliminary working draft — internal lead

Jahn K. Hakes and Raymond D. Sauer, "Effects and Valuation of Fielding
in Major League Baseball: A Play-by-Play Analysis", October 31, 2002.
https://www.researchgate.net/publication/228809348_Effects_and_Valuation_of_Fielding_in_Major_League_Baseball_A_Play-by-Play_Analysis
Alternate accessible copy:
https://www.academia.edu/29477952/Effects_and_Valuation_of_Fielding_in_Major_League_Baseball_A_Play_by_Play_Analysis

Section 3 and Table 8 describe higher batted-ball error rates with
runners aboard at zero and one out, but not at two outs. The denominator
is batted balls and the occupancy partition is empty versus any runners.
This provides a valuable specific historical comparison, distinct from
our lone-first comparison pooling outs. The draft also considers
changes in win probability after events.

IMPORTANT: the accessible draft explicitly asks readers not to cite it
without permission. No final published version was located in this
targeted search. Treat it as an internal bibliographic lead; do not
include it in the publication bibliography or quote its table until
permission is obtained or an appropriately citable version is located.
The published Ruane article independently establishes prior art.

## 2. Errors are official scoring decisions, not a complete defense measure

### Kalist and Spurr (2006)

David Kalist and Stephen Spurr, "Baseball Errors", Journal of Quantitative
Analysis in Sports 2(4), 2006. DOI: 10.2202/1559-0410.1043.
https://doi.org/10.2202/1559-0410.1043

Publisher abstract: associations with fielding quality and playing
conditions, and evidence of historical home-favoring scorer bias.
This supports separating actual fielding clubs from designated home
game populations and treating scorer decisions as a measurement issue.
It does not establish the magnitude or persistence of scorer bias
in 2023–2026; home/away differences alone do not identify bias.
Full article details were not verified.

### MLB, official glossary

Error: https://www.mlb.com/glossary/standard-stats/error
Ordinary effort: https://www.mlb.com/glossary/rules/ordinary-effort
Official scorer: https://www.mlb.com/glossary/rules/official-scorer

The official error classification entails scorer judgment against a
standard of ordinary fielding effort, and includes certain misplays
allowing runner advancement. Rule 9.12 is the relevant scoring rule.
An event without a charged error is not necessarily a successful
defensive play. Unreachable hits and errors on runner-only plays make
error counts unsuitable as a comprehensive ranking of defensive skill.

### Jensen, Shirley and Wyner (2009)

Shane T. Jensen, Kenneth E. Shirley and Abraham J. Wyner,
"Bayesball: A Bayesian Hierarchical Model for Evaluating Fielding in
Major League Baseball", Annals of Applied Statistics 3(2), 2009.
DOI: 10.1214/08-AOAS228.
https://doi.org/10.1214/08-AOAS228
Open preprint abstract: https://arxiv.org/abs/0802.4317

Abstract: combines spatial batted-ball information and hierarchical
modeling to estimate individual fielding performance over 2002–2005.
This is a different estimand from our officially charged error risk.
It motivates partial pooling and difficulty adjustment rather than
interpreting the raw state risks as intrinsic fielding skill.

### Statcast: modern defensive metrics

MLB, "Outs Above Average": https://www.mlb.com/glossary/statcast/outs-above-average
MLB, "Fielding Run Value": https://www.mlb.com/glossary/statcast/fielding-run-value

Tracking-based defensive measures incorporate opportunities and
difficulty and aggregate contributions on outs or run scales. They
are complements, not synonyms, for charged-error frequencies.
The present project does not link Statcast plays or claim to reproduce
these measures.

## 3. Defensive efficiency and the changing run environment

Baseball Prospectus, "Prospectus Idol Entry: Idol Fielding" (2009),
https://www.baseballprospectus.com/news/article/8933/prospectus-idol-entry-idol-fielding/
attributes the introduction of DER to Bill James's 1978 Baseball
Abstract. This is a secondary historical source, not a checked copy
of the original Abstract. Our operational DER formula is defined
in M2b and M3; comparisons across providers require matching
reach-on-error, interference and balls-in-play conventions.
Do not infer that a team with few errors necessarily has strong range.

Dan M. Kahan, "Fielding before and after baseball's great
transformation", Journal of Sports Analytics 11 (2025), DOI: 10.1177/22150218251349133.
https://doi.org/10.1177/22150218251349133

The article studies long-run team-level relationships among fielding,
pitching and runs allowed, using several traditional and tracking
metrics. It reports a decline in the share of between-team runs-allowed
variation associated with fielding relative to fielding-independent
pitching. This is an aggregate historical finding, not a test of our
conditional error risks. It motivates reporting a batted-ball or
batter-event sensitivity and discourages interpreting a stable
per-event error rate as stable defensive talent.

## 4. State transitions, run expectancy and what errors cost

Bruce Bukiet, Elliotte Rusty Harold and Jose Luis Palacios,
"A Markov Chain Approach to Baseball", Operations Research 45(1),
1997. DOI: 10.1287/opre.45.1.14.
https://doi.org/10.1287/opre.45.1.14
Institutional abstract: https://digitalcommons.njit.edu/fac_pubs/16871/

The paper uses a Markov model to obtain run distributions and analyze
batting orders and team results, with scope for defensive effects.
It supplies mathematical context for the state-space representation.

FanGraphs Sabermetrics Library, "RE24":
https://library.fangraphs.com/misc/re24/

Run expectancy concerns future runs through the end of a half-inning.
In conventional run-expectancy notation, a realized transition has value

    r + RE(s_after) - RE(s_before),

with RE set to zero at the completed half-inning. Our M2c scoring
statistic instead measures whether a run scores on the current event,
and has no causal interpretation. An error on a bases-empty play
can have positive transition value even though no run scores immediately.
A future RE24 analysis would add substantive mathematical content;
it requires explicit handling of incomplete walk-off innings,
extra-inning starting runners, and the target run-expectancy population.
A comparison against a no-error counterfactual would additionally
require a defensible model of the alternative play. No such causal
model is implemented here.

MLB, "Unearned Run": https://www.mlb.com/glossary/standard-stats/unearned-run
provides a separate official scoring construct; neither RE24 nor
our current-event scoring measure equals the official unearned-run
classification.

Retrosheet, "Event Files": https://www.retrosheet.org/eventfile.htm
documents event advances, scoring and error annotations; RBI and
earned-run annotations are distinct from a runner scoring.
Chadwick documentation: https://chadwick.readthedocs.io/

## 5. Statistical methodology

A. Colin Cameron and Douglas L. Miller (2015), "A Practitioner's
Guide to Cluster-Robust Inference", Journal of Human Resources
50(2), 317–373. DOI: 10.3368/jhr.50.2.317.
https://doi.org/10.3368/jhr.50.2.317

James G. MacKinnon, Morten O. Nielsen and Matthew D. Webb (2023),
"Cluster-robust inference: A guide to empirical practice",
Journal of Econometrics 232(2), 272–299.
DOI: 10.1016/j.jeconom.2022.04.001.
https://doi.org/10.1016/j.jeconom.2022.04.001

These methodological guides address dependence within clusters,
choice of clustering level and limitations of asymptotic inference.
Game-level influence covariance in M2c is a ratio-estimator application
of the general sandwich principle, not a novel statistical method.
Games sharing a team or series may be dependent. Coarser resampling
and appropriate team dependence checks should be treated as sensitivity
analysis, not automatically as exact inference. In particular, a
game involves two teams, so clustering merely by the designated home
team does not account for all shared-team dependence.

Sture Holm (1979), "A Simple Sequentially Rejective Multiple Test
Procedure", Scandinavian Journal of Statistics 6(2), 65–70.
https://doi.org/10.2307/4615733
M2c applies this standard multiplicity adjustment to its three primary
tests. It cannot cure poorly calibrated marginal p-values.

## 6. Contribution matrix

| Question | Earlier work | Present book |
|---|---|---|
| Do errors depend on the situation? | Ruane: yes, by 24 states and out type | Modern replication/extension, all charged-error events |
| Does the runner/outs pattern survive a common event definition? | Direct historical comparison needs matching populations | PA-only sensitivity done; batted-ball and out-type sensitivity proposed |
| Do patterns change across years? | Ruane examines historical player/park variation; not the same omnibus null | Four modern seasons, additive state contrasts and common weights |
| Are error rates equivalent to defensive value? | Spatial and tracking methods show why opportunity matters | Explicitly different estimand; DER is descriptive |
| What is the run impact? | Markov models, RE24 and defensive run metrics | Current-event scoring association, not causal run cost |
| How robust is inference? | Established clustered-inference literature | Game clusters implemented; series/shared-team dependence open |

A suitable claim for the revised book: "We revisit established
situational findings using four recent complete seasons and a
reproducible charged-error definition. We estimate conditional risks
and compare additive state contrasts and standardized seasonal rates
with game-clustered uncertainty." No priority claim is supported.

## 7. Recommended M4b protocol (not yet implemented)

1. Re-extract validated events with batted-ball type, batter-event flag,
   charged-error count, primary event code, pre-play state, game and
   team identities. Preserve unknown classifications rather than
   silently assigning ground/fly categories. Verify M2 totals.
2. Compare empty vs any occupied bases separately at each out count
   among batted balls, and repeat with all events and batter events.
   Add a Ruane-style out-type analysis only after specifying exact
   numerator and denominator, including failed choices and dropped
   third strikes. Label a modern analogue as such if his historical
   coding cannot be reconstructed.
3. Decompose state-dependent risk into event-type composition and
   within-type differences. For mutually exclusive exhaustive types
   t, P(E|s) = sum_t P(t|s) P(E|s,t). A symmetric two-state
   decomposition uses averaged type weights and averaged type risks.
   Do not interpret either component causally: observed play outcome
   may itself be affected by the error. Treat event types with
   structural zeros explicitly.
4. Re-estimate the central empty/first contrast and state dependence
   under series-block and shared-team dependence sensitivity. Define
   series from actual schedule/game identities, handle doubleheaders
   and neutral sites, and document independent-cluster assumptions
   and limited effective cluster counts. Prefer effect sizes and
   uncertainty over literal extreme chi-square tails.
5. Consider a predeclared binary-risk model with season, outs,
   occupancy and event mix, checking separation and sparse states.
   Do not silently substitute a multiplicative model for the
   existing additive interaction hypothesis. Report model-based
   marginal risk contrasts with explicit reference weights.

RE24 and error-labelled transition graphs are proposed for a later
extension, not required for accepting M4b. No new numerical analysis
or changes to M2/M3 results were made during M4a.

## Deliverables

This report, a chapter-ready LaTeX insert, and a matching bibitem
fragment are version-controlled. The insert is not yet incorporated
into the M3 chapter; M4d will integrate it after M4b, and the editor
can review attribution and placement first. The bibliography excludes
the restricted preliminary draft. Links were inspected in this search
on 2026-12-31; metadata not verified beyond the cited sources is not
invented.
