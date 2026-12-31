# M4d — Manuscript production

## Contents

The approved M4c plan is implemented as a modular LaTeX book
in publication/book.tex, with seven chapters and three appendices.
The original M3 statistics chapter is preserved as a standalone draft;
the book generator creates a book-specific copy and inserts the M4b
composition and dependence sections before its scoring section.
The M4a published bibliography is incorporated in a single bibliography.
The restricted preliminary Hakes–Sauer draft is not cited.

The run-expectancy chapter presents the 25-vertex labelled directed
graph, realized transition values, absorbing Markov model, exact
initial-state flow proposition, empirical Bellman residual identity,
and the same-origin/same-successor arrival-label comparison.
All numerical research tables and prose macros are generated from
the validated M2c and M4b outputs. The historical reconciliation
counts in Appendix C are fixed facts of the completed M2a.1 audit,
not newly generated season statistics.

The companion publication/book-team-supplement.tex contains the
existing annual actual-club tables and all 120 designated-home-game
club-season pages, with a clickable year/club index. The main
volume includes a short Baltimore comparison and a guide to the
supplement rather than duplicating those 120 pages.

The title and byline follow the approved M4c design. The preface
proposes an explicit AI-assistance and referee acknowledgment;
the final byline and wording remain subject to editorial approval.
The book is a manuscript draft, not the final refereed edition.

## Reproduction

Retrieve the two successful workflow artifacts:
- M2c run 52976103224, artifact 18334383545
- M4b run 52988613504, artifact 18339507488

Unpack them into separate m2c/ and m4b/ directories. From the repository
root, use a fresh output directory:

    python3 publication/generate_book.py m2c m4b publication/generated
    cd publication
    pdflatex -interaction=nonstopmode -halt-on-error book.tex
    pdflatex -interaction=nonstopmode -halt-on-error book.tex
    pdflatex -interaction=nonstopmode -halt-on-error book-team-supplement.tex
    pdflatex -interaction=nonstopmode -halt-on-error book-team-supplement.tex

Run again if references require another pass. Requires standard-library
Python and a TeX distribution with TikZ, PGFPlots, booktabs, hyperref,
placeins, Latin Modern and microtype. The M4d workflow compiles both
new PDFs and the previous M3 standalone PDFs. The workflow's manual
inputs accept successful replacement M2c/M4b runs when artifacts
expire. Both datasets must have identical validated M2b database
manifests; this edition intentionally selects 2023–2026. The underlying
statistical programs can be used for other modern seasons, but edition
prose and scope must be reviewed rather than blindly changing the date.

## Validation and output

The book generator checks input CSV hashes, equality of the M2b
database manifests, season/league totals, and the M4b event file hashes.
It independently streams the eligible event paths, checks adjacency
and suffix sums, counts completed halves and runs, and checks the
initial fitted expectancy and aggregate observed RE24 identity.
The arrival-label table is regenerated from adjacent events.
The FLE7 self-loop is checked against the M1 ledger; the raw historical
record itself is quoted from the original edition, not reconstructed.
The opening trace is a compact sequence of validated transitions,
not a new full play-by-play narrative.

M3's generated/manifest.json records hashes of its generated fragments;
generated/book/manifest.json separately records book-only fragments
and the additional audit counts. The workflow preserves PDFs, sources,
generated data fragments and compilation logs as an artifact.

No new inferential history-dependence test, causal run valuation,
exact historical Ruane replication, fitted binary regression or
full high-dimensional dyadic test is claimed. Those limitations
are explicit in the manuscript. The original historical PDF and
M0–M4b statistical algorithms are unchanged. M4e is the independent
mathematical, computational and editorial review.

## Verified build and inspection

Successful [workflow run 52993693793](https://github.com/wdjoyner/baseball-analysis/actions/runs/52993693793) at commit `73450f992d4534e590f2038bfcf0b26e426cccd6` passed all 52 regression tests, all generator provenance and path checks, and three LaTeX passes for each of four PDFs (37-page main volume, 129-page indexed supplement, 16-page M3 chapter and 126-page M3 supplement). No overfull boxes, duplicate destinations or undefined references/citations were reported by the final build gate. The full [artifact](https://github.com/wdjoyner/baseball-analysis/actions/runs/52993693793/artifacts/18340264362) includes generated source and logs. The main volume and revised supplement were also regenerated/compiled locally and representative rendered pages inspected. The supplement's 120 index links were independently checked to target 120 distinct club-season pages. The main volume is more compact than the planning estimate; no padding was added. Independent full-manuscript review remains M4e.

## Response to Neon's second referee report (Draft 2)

The referee reports the principal Chapter 4–5 proofs and cross-chapter
counts reconcile. We incorporated the proposed notation, accounting,
rounding, typography, cross-reference and exposition corrections. The
shared-franchise estimator is explicitly identified as a dyadic
inclusion-exclusion covariance; similar game and schedule-block
standard errors do not imply negligible autocorrelation in general.
The one zero-out pattern is described without asserting its cause.
The Markov table now combines exposure, observed and fitted values
and their difference, replacing the duplicated display. Appendix C
specifies that 11 ambiguous keys cover 12 records on each side.
Internal milestone shorthand is removed from narrative prose, with
literal paths retained for reproduction. The byline is unchanged;
the acknowledgment uses generic AI-system attribution pending editor
approval. The Bayesball DOI already contains the letter O; Kitagawa's
1955 published paper is now cited for the symmetric decomposition.

Additional verified, descriptive diagnostics use the original validated
artifacts: all 65 empty-base non-batter events are FLE-coded errors
(30, 17, 18 by out count). The generator checks the event IDs against
the error ledger. The MH risk ratio excluding non-batter strata is
1.586939529, with 48 supported strata, versus 1.484737391 with all
six types (60 supported strata). The separate-season Pearson
correlations between 30 actual-club event risks and DER are -0.209,
0.047, -0.500 and -0.213 for 2023–2026. These are generated directly
from the verified inputs, without inferential or causal claims.
The covariance estimates and previous computational results remain
unchanged. The final compilation and review record is separate from
this response.

## Fable referee response (Draft 3)

Fable (Claude) independently rebuilt the four-season pipeline at the
Draft 1 commit and verified the statistics and Chapter 4–5 proofs.
Draft 3 supersedes the misleading all-event composition presentation:
we retain its algebra and report the logging asymmetry, but use an
all-exposure numerator split and restricted batter/contact symmetric
comparisons. The added diagnostics are generated from the validated
archives by publication/referee_diagnostics.py. The empty unknown
contact category is identified explicitly. Catcher's interference
and its exclusion sensitivity are documented. The arrival-label
comparison now includes a game-cluster interval and explicit caution;
opening and revisiting state zero are separately summarized. A
completed-innings 1–8 expectancy sensitivity is also included.

The shared-franchise standard error is larger for the central contrast;
this does not supply a universal multiplier for other intervals or
Wald statistics. Fable's season relabeling simulation was not rerun
because its companion scripts were not attached; we retain the
small-cell and reference-distribution caveat rather than present
that simulation as independently reproduced or as an exact permutation
test under the actual schedule. The full primary-event breakdown is
not reproduced here; the interference count and number of charges
per event are checked instead. Lindsey's early work is cited, the
flow proposition is numbered, the hypothesis and runner accounting
are displayed, and the glossary, closing summary, reproduction paths,
referee roles and bibliography have been refined.

Editorial decisions pending approval: the approved seven-chapter book
architecture, 11-point Latin Modern typography, title, numeric
bibliography, historical reconciliation appendix and existing license
are retained rather than mechanically applying every paper-style rule.
No author email or change of license is made without approval.
The original statistical algorithms and the historical PDF are unchanged.
