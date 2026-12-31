# M4b — Robustness, composition and run expectancy

## Scope

This milestone extends M2c without changing its definitions or results.
The underlying data are the same modern regular-season Retrosheet
events. The M1 state parity gate, M2b per-game checks, and exact
M1 error-event and M2b league-side state parity are repeated.
The new extraction includes inning, pre/post state, runs on play,
runs later in the half-inning, batter-event and batted-ball codes,
primary event code, errors and club/park identifiers. No player
identifiers are emitted. See Chadwick's field documentation:
https://chadwick.readthedocs.io/en/stable/cwevent.html

## Event populations and historical comparison

A contact event is a batter event with primary code 2 or 18–23
(generic out, primary error, fielder's choice or hit). This includes
home runs and foul outs; it is not the conventional BIP denominator
that excludes home runs. Contact is subdivided by Chadwick's
batted-ball code into ground (G), air (F, L, P), and unknown (all
other or missing codes). Other events are strikeouts (primary code
3 with batter flag), other batter events, and non-batter events
(labelled runner_only, which also includes non-batter foul errors).
These six disjoint types exhaust the M2 event population.

The restricted modern out-type analogue uses batter events with
primary code 2, 3 or 18, excluding sacrifice hits. Its numerator
is primary reach-on-error (code 18); charged-error plays are also
reported. It excludes all primary fielder's choices and does not
recategorize dropped third strikes as reach-on-error. It retains
unclassified contact and combines all airborne types. These rules
do not reproduce Ruane's expanded reach-on-error coding exactly,
so the results are a modern analogue, not a claim of exact replication
or a direct historical trend. See M4a and Ruane's original:
https://www.retrosheet.org/Research/RuaneT/error_art.htm

The occupancy table compares empty, any occupied and lone-first
states, separately by outs, season and all/batter/contact population.

## Symmetric composition decomposition

For empty bases (a) and lone first (b), write w_at and w_bt for type
shares and p_at and p_bt for conditional error probabilities.
The exact identity on shared support is

    w_bt p_bt - w_at p_at
      = (w_bt-w_at)(p_at+p_bt)/2 + (w_at+w_bt)(p_bt-p_at)/2.

Types absent from one population contribute their observed net
weighted risk to a separate exclusive-support term. No missing
conditional rate is set to zero. The three summed components equal
the overall risk difference exactly (checked to numerical tolerance).
Compute this separately for each out count and with outs pooled,
by year and pooled across years. These are descriptive components;
event outcomes, and hence the classification itself, can be affected
by an error. They do not identify causal mechanisms.

As an alternative multiplicative summary, report the Mantel–Haenszel
common risk-ratio estimate for lone first versus empty bases, stratified
by season, outs and observed type. If n,e are empty exposure and errors
and m,f are lone-first exposure and errors in a stratum, the estimate is

    RR_MH = sum(f*n/(n+m)) / sum(e*m/(n+m)).

Only positive exposure in both groups is included. Report supported
and unsupported strata. It is a descriptive alternative to the M2c
additive contrasts, not a fitted logistic model or a causal estimate;
heterogeneous risks and outcome-dependent type coding matter. No
confidence interval is claimed for the MH ratio at this stage.

## Dependence sensitivity

The central pooled contrast is the difference between lone-first and
empty-base error probabilities, with outs pooled. Its game influence
values use the same ratio linearization as M2c. Three covariance
choices are reported:

1. Independent games: G/(G-1) times the sum of squared game influences.
2. Independent schedule blocks: cluster the same influences by season,
   ordered home/away clubs, park, consecutive calendar dates (same-day
   doubleheaders retained). Start a new block after a gap greater than
   one day. These are reproducible schedule proxies, not official
   series IDs; unusual scheduling can split or join actual series.
3. Shared-franchise (dyadic) sensitivity: sum squared franchise
   influence sums minus sum squared unordered franchise-pair sums.
   Inclusion-exclusion counts each pair of games sharing either
   franchise once. OAK/ATH are mapped to the same franchise across
   seasons. No finite-cluster correction is applied. This estimator
   can be negative; in that case its interval is blank, not clipped.

All intervals are pointwise normal approximations; the dyadic estimate
has only about 30 franchises and is not a definitive inferential
replacement. Other common shocks and serial dependence are possible.
Leave-one-franchise-out contrasts are descriptive influence checks.
The high-dimensional 69-df test is not re-estimated with dyadic
covariance, which would require more careful rank and small-cluster
methods. Neither failure to reject nor stability of the point
estimate establishes equivalence.

## Run expectancy and error-labelled transition graph

Primary population: **completed half-innings in innings 1–9**.
Exclude extra innings (automatic runner and a different population)
and incomplete regulation half-innings (including walk-offs).
This estimates expectancy conditional on half-inning completion in
regulation, not the uncensored counterfactual future of walk-off
innings. It does not change M2's all-event denominator.

A state is indexed by s=8*outs+base_mask, with first/second/third
base bits 1,2,4. Terminal state 24 represents the third out and
has expectancy zero. Every within-half adjacent state is checked
against the preceding post-state; the reported future-run counts
are independently reconstructed by reverse summation of event runs.
Game scores and error totals are checked against the game log.

For each season and pooled, estimate R(s) as the sample mean of runs
on and after events starting at s in the eligible half-innings.
Thus R(s) weights state visits, not half-innings. For each edge
(s,t,e) with binary error label e, record its frequency and actual
runs. The mean realized transition value is

    mean(r | s,t,e) + R(t) - R(s).

The graph is a directed multigraph in the sense that error and
non-error edges can coexist between the same pair of vertices;
self-loops are permitted. A graph edge's mean run value is not a
causal error cost. Summing along a completed half-inning telescopes
to actual runs minus R(initial state). The exact suffix conservation identity uses actual later runs,
conditional on the edge rather than the marginal successor state:

    N_s R(s) = sum_t,e [total_runs(s,t,e) + total_later_runs(s,t,e)].

The code checks that identity with integers and separately fits an
absorbing Markov model. If P is the empirical transition probability
matrix on the 24 transient states and b is mean immediate runs,
the fitted potential M solves (I-P)M=b. A pivoted linear solve and
Bellman residual check verify the solution. In general R need not
equal M: the actual future runs following a specific transition
may differ from the marginal average at its successor. The output
includes the observed expectancy, fitted Markov expectancy, and
observed Bellman residual b+PR-R. These are in-sample diagnostic
quantities, not out-of-sample predictions or proof of a true
Markov process. No
error-free counterfactual is assumed, and no unearned-run attribution
is attempted. The per-season summaries use that season's own
expectancy surface; pooled summaries use the pooled surface.

## Usage

After the M1/M2b season pipeline:

    python robustness_stats.py extract 2026 data/2026/events data/2026/gamelogs/GL2026.TXT results/2026 statistics/2026 robustness-input/2026

Repeat by year, then:

    python robustness_stats.py analyze robustness robustness-input/*
    python -m unittest discover -s tests -p 'test_*.py' -v

Use fresh directories and the actual game-log filename. The M4b
workflow performs these steps for the chosen seasons and preserves
input manifests, extracted event records, validation logs and
the generated tables with hashes.

Output CSVs: type_state, out_type_analogue, occupancy_risks,
decomposition, decomposition_summary, dependence, leave_franchise_out,
run_expectancy, transitions, re24_summary. The manifest records
the principal numerical summaries and input/output hashes.

The results are intended for the revised book's statistics chapter.
No changes to the existing publication PDF or M2 estimates. A fitted
binary model, more elaborate multiway/small-cluster inference and
out-of-sample run expectancy are possible subsequent extensions.
