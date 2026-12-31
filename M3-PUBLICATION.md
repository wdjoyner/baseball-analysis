# M3 — Automated publication materials

## Scope

The dedicated chapter *The Mathematics of Fielding Errors* is a draft for
the revised edition. It separates state exposure from conditional error
risk, explains the 24-state model and game-clustered covariance, discusses
the three primary tests, and distinguishes scoring association from
causation. The original book PDF is unchanged. Chapter placement,
numbering, typography and final author/contributor attribution are
editorial decisions for the revised book (M4).

## Build

The generator reads the combined M2b database and M2c comparisons and
checks SHA-256 hashes, season coverage, league counts, state counts,
and pooled counts before writing any output. It writes into a fresh
directory and does not silently overwrite an existing one.

Use the validated artifact from a successful M2c run, or reconstruct the
data using the commands in M2B-SEASON-DATABASE.md and
M2C-COMPARATIVE-ANALYSIS.md. Unzip the artifact into a working directory
so it contains database/ and comparisons/.

From the repository root:

    python3 publication/generate.py /path/to/validated/database /path/to/validated/comparisons publication/generated
    cd publication
    pdflatex -interaction=nonstopmode -halt-on-error statistics-chapter.tex
    pdflatex -interaction=nonstopmode -halt-on-error statistics-chapter.tex
    pdflatex -interaction=nonstopmode -halt-on-error team-tables.tex
    pdflatex -interaction=nonstopmode -halt-on-error team-tables.tex

Requires standard-library Python, a TeX distribution with booktabs,
TikZ, PGFPlots, Latin Modern and hyperref. No SageMath or Python
graphics/statistics package is needed to generate the publication
materials. Chadwick is needed only to regenerate the underlying data.

The GitHub Actions M3 workflow builds from a selected successful M2c
run. Its default is the previously verified run 52976103224. When
GitHub's artifact expires or the dataset changes, rerun the M2c workflow
and supply its successful run ID via M3's workflow_dispatch input.
The current generated tables and PDFs are workflow artifacts, not
permanently checked-in binaries. The LaTeX source, generator, test
suite, and numerical records are version-controlled.

## Files

- publication/statistics-body.tex: chapter body, ready to include in a
  later master book file.
- publication/statistics-chapter.tex: standalone book-class wrapper
  with chapter, yearly club summaries and an example team fragment.
- publication/team-tables.tex: separate complete team-table supplement.
- publication/generate.py: creates all tables and the data-dependent
  PGFPlots/TikZ figures.
- publication/generated/macros.tex: numeric prose macros, including
  dynamic decisions at the 5% level.
- publication/generated/manifest.json: input and output hashes.
- publication/generated/teams/YEAR-CLUB.tex: individual home-game
  fragments (three tables per fragment); actual fielding-club annual
  summaries are separate. For 2023–2026 there are 120 team fragments.

The base-out schematic is handwritten TikZ. The heatmap and season
plots are generated from the validated data; intervals are pointwise
game-clustered 95% normal intervals. Numbers in prose are also generated
from the data, not copied manually. The chapter retains all M2c
inferential limitations. A literature review and possible sensitivity
analyses remain future work; no priority or causal claim is made.

## Acceptance

All Python regression tests must pass, both standalone PDFs must
compile twice without undefined references or overfull boxes, and the
publication inputs must pass the hash and count checks. Inspect the
rendered chapter and sample team pages before integrating into the
full book. A LaTeX compilation is not a statistical peer review.

## Build results

The first successful [publication build](https://github.com/wdjoyner/baseball-analysis/actions/runs/52978495993)
passed 44 tests and compiled both PDFs twice. The editor preview was
then improved to place each club-season's three tables and conditional
rates on one page. The revised generator was run against the original
validated M2c archive and both revised PDFs were compiled twice locally
without overfull boxes or undefined references. The revised draft is
13 pages, including the chapter, four yearly club summaries and the
Baltimore 2026 example; the complete team supplement is 126 pages.
All 133 generated LaTeX fragments are traceable to the validated inputs.
The revised rendered example and initial chapter pages were inspected.

## Neon referee response (revision 2)

The referee independently reports agreement of the printed league,
state, exposure, test, and club-table values, and requests improvements
in notation, statistical exposition, and layout. The chapter now:

- defines the ratio influence vectors with unambiguous indices, explains
  centering, uses a consistent transpose, gives the contrast covariance
  and Wald formula, and proves invariance under a nonsingular change of
  contrast basis;
- states the three null hypotheses and their degrees of freedom explicitly,
  distinguishes nominal asymptotic tails from literal calibration, explains
  the other ratio-estimator intervals and zero-denominator behavior, and
  clarifies the exploratory status of the analysis;
- defines DER components, Retrosheet/Chadwick terminology, and the distinct
  exposure and error-risk hypotheses, includes relevant baseball context,
  and clarifies noncausal interpretation of scoring probabilities;
- cites every numbered table and figure in the text, adds a float barrier,
  pads heatmap headers, identifies out-count dots, clarifies the actual-club
  appendix risk and Retrosheet team codes, and uses EP rather than E for
  error plays in state tables.

Two points were handled with additional precision. The maximum absolute
crude-to-standardized difference is 0.0056295 percentage points (0.006
when rounded to three decimal places), not 0.005. The generator computes
this directly, as well as the pooled crude error-play scoring probability,
empty-base exposure share and smallest season-state error count. The
2,429-game seasons are explicitly reconciled with the independent
Retrosheet game logs; no specific cancellation cause is asserted without
separate verification. Exact numerical p-values remain in the tables
as nominal reference probabilities, preserving the original results.
No changes to M2 statistical computations or the historical PDF.
