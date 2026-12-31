# M5a — Mathematical foundations and continuity

This revision follows the editor's request to define the general
mathematical objects carefully before simplifying them.

## Crosswalk (first edition, 2024-11-21)

Source: original PDF, Chapter 2 pp. 19–66, Chapter 3 pp. 67–74,
and representative team-chapter definitions. Source extraction from
the M2a audit, job 163989428762. The original PDF remains immutable.

| Original material | Second-edition location and treatment |
|---|---|
| §2.1.1 Markov definition | Ch.2 precise stochastic process, Markov property, time homogeneity, row-stochastic matrix, absorption, weighted graph and elementary example |
| §2.1.2 two-team model | Ch.2 separate visiting/home transition kernels and combined model with reset conventions; no assertion of empirical Markov property |
| §2.1.3 8- and 10-coordinate states | Ch.2 formal domains and event-boundary convention, count and unknown-count handling, explicit 10→8→4 projection |
| Conservation of Runners Law | Ch.2 original name restored, corrected pre/post indexing and accounting assumptions retained |
| Infinity plays | Ch.2 and glossary, self-loop relative to a chosen encoding, original FLE7 example |
| State resets | Ch.2 terminal result vs subsequent reset, batting order, extra innings |
| 24-state graph | Ch.5 restores definition as historical feasibility graph, distinguishes new empirical terminal multigraph; original 182-edge count could not be reproduced; relaxed 274-pair enumeration and observed support added |
| §2.1.4 Uniformity Hypothesis | Ch.4 retains precise exposure hypothesis, separate from equality of conditional risks |
| §2.2 Retrosheet notation | Ch.2 and App.B restore eight original record types, field and position codes, selected pitch symbols, event modifiers and advances, several historical examples, schematic fielding diagram |
| §2.3 Orioles opener | App.B selected historical examples and existing independently validated nine-event trace; not entire raw record |
| §2.4 transition frequencies | Ch.5 observed edge frequencies and Markov estimator; historical 35% Rule re-estimated using joint and conditional frequencies from the verified archive |
| §3.1 UZR, DRS, OAA, RED, TZR, SDI, DRA | Ch.3 definitions restored, historical 2013 SDI composition distinguished from current sources |
| §3.2 DER | Ch.3 existing operational formula and opportunity caveats retained |
| §3.2 normalization | Ch.6 explicit signed standardized scores with population standard deviation |
| §3.3 club errors | Ch.3 and Ch.6 existing actual-club versus designated-home distinction; prior ambiguous E subscripts not reused |
| Team chapters | Existing supplement and machine-readable ledger; detailed historical narratives remain in first edition |

New material: strong lumpability criterion with proof and matrix
formulation, finite three-state counterexample, weak-vs-strong
distinction, conditions for preserving expected rewards and reward
distributions. This is classical theory (Kemeny and Snell), not
a newly claimed theorem. No empirical test of lumpability is made.

Scope and remaining limitations: this is a foundational continuity
revision, not a claim of an exhaustive audit of every one of the
1,347 original pages. The historical legal graph's reported edge
count has not been independently reconstructed, the complete
Retrosheet hit-location grid is linked rather than replicated,
and the full historical legal-graph construction remains unresolved.
The original post-play indexing and doubly stochastic footnote
are not repeated. Claude independently located the quoted historical raw examples
verbatim in the current 2023 event files.
The statistical code, committed generated tables and numerical
research results are unchanged. No new license, tag or release
is created by this revision.

## Response to Claude's PR 16 report

Claude's report (December 31, 2026, reviewed head 37bfdb9) confirms
the mathematics, 52 tests and the 49-page build at that head. The
revisions clarify countable-state lumpability, the shared clock and
absorption convention, unused kernel rows, the proof's conditioning
step, and reward preservation via powers of transient matrices.
A positive lumpability example accompanies the counterexample.
The extended-state example, displayed tuple, glossary and float
placement were revised. The existing book citation-key scheme is
retained. The pre/post-indexing revision is recorded here rather
than discussed as an editorial change in the running text.

Independently reproduced from SHA-256-verified M4b archive 18339507488:
274 relaxed nonterminal pairs (24 loops) and 19 terminal pairs;
267 observed batter nonterminal pairs and 17 terminal pairs;
268 all-event nonterminal pairs and 17 terminal pairs. All observed
pairs belong to the relaxed enumeration. The relaxed model does not
encode every baseball rule and is not an exact legal-graph count.
The 35% Rule numerator counts are 122056, 90158, 72276, giving
284490/758762 = 37.49397044132416%; conditional on empty bases,
284490/414138 = 68.69449313996784%. See
publication/audit_state_graph.py for reproduction. The numerical
chapter additions are descriptive and use the same pinned data.

SABR's November 22 calculation notice confirms the historical
70/30 group weights. Its earlier results page swaps RED and Total
Zone between the groups. Both sources are cited, rather than silently
reconciling that discrepancy. The referee's verbatim-record checks
are attributed to Claude, not represented as a new independent
raw-file audit by the author. Final CI status is separate from the
referee's earlier successful build.
