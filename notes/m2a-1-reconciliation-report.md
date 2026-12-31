# M2a.1 — Reconciliation of the 2023 error analysis

## Scope and result

This is an audit of the immutable November 21, 2024 PDF and the
M1-validated current Retrosheet 2023 season. No historical PDF
values or official current event counts are modified. The
computational run used 2,430 games, 190,414 plays, 2,483 error
plays and 2,517 charged errors. There were zero game-state
discrepancies with Chadwick.

The successful run is [52970049411](https://github.com/wdjoyner/baseball-analysis/actions/runs/52970049411),
at code revision 75252bc20d5ade2d20545168b9d7d0c5d31293c0. All nine
M2a and M2a.1 regression tests passed. The permanent numerical
summary is in [m2a-1-reconciliation-2023.json](m2a-1-reconciliation-2023.json).
The full [audit artifact](https://github.com/wdjoyner/baseball-analysis/actions/runs/52970049411/artifacts/18331118551)
contains the detailed comparison, validation records and source hashes.

## Source extraction

All nine *season-summary* extraction warnings from M2a are resolved.
Philadelphia (p.920) and San Francisco (p.1052) have extra RBI/no-RBI
columns. Philadelphia also uses the wording "while an error" rather than
"because of errors". The Dodgers chapter (pp.636–637) genuinely omits the
position table; that omission is not a zero-valued table.
There are now 1,567 comparable published cells: 1,316 agree and 251 differ.

The printed game ledger contains explicitly numbered doubleheaders,
and some fielder lines list two positions, including two identical
positions. The extractor now recognizes both, preserving multiple
credits rather than assuming that every printed block contains just
one individual error.

Three ledger extraction warnings remain: incomplete printed fielder
lists in HOU 20230602 and NYA 20230528, and an incomplete block in SFN
20230611. These are separately recorded; they are not silent imputations.
Rendered pages should be spot-checked by the editor before publication.
The source was inspected using layout-preserving PDF text extraction;
the original 2024 data archive and rendered-page review are not
available in the authoring environment.

## Event reconciliation

| Quantity | Count |
|---|---:|
| Extracted printed ledger blocks | 2482 |
| Current error plays | 2483 |
| Unique matches | 2466 |
| Printed-only records | 4 |
| Current-only records | 5 |
| Ambiguous keys | 11 |
| Printed/current records in ambiguous keys | 12 / 12 |
| Matched run-delta disagreements | 29 |
| Matched base-out disagreements | 11 |
| Matched home/visitor attribution disagreements | 24 |
| Of those, in innings >= 10 | 24 |
| Matched events with multiple current credits | 31 |

A match uses home and away clubs, date, inning, defensive side as
identified by the raw batting-side field, and normalized event notation.
Where the printed ledger specifies a doubleheader game number, that
number must agree with the current ID. The printed fielder-side label is
not a matching key: it is an independently audited quantity. Only unique
compatible matches are used, and the three annotation characters ! # ?
are ignored. This is a conservative correspondence, not a proof of
identity based on full original game IDs or a vintage archive.

## Concrete historical defects

The supplied historical baseball2.py, function errors_in_homegames,
tests ply0[7] against "0" or "1". In a record such as play,10,0,...,
that character is a comma, not the batting side. The code's attribution
logic is invalid in two-digit innings. All 24 observed matched
attribution disagreements occur in extra innings. This is strong
evidence of a historical reporting/attribution defect, although the
exact historical executable and hand-editing history cannot be recovered.

The same function takes the first textual E credit. The PDF, however,
explicitly includes many multi-credit records, so it is incorrect to
assume that every historical table counted only the first E. The
individual-error versus error-event distinction is essential.

A legacy docstring says that opening plays are omitted, but the supplied
states_on_before_play helper has explicit handling for the first play.
No remaining current-only record has event ID 1; therefore we do not
attribute any measured residual to opening-play omission.

The old code uses a lengthy case-by-case state parser and accumulates
score differences derived from that parser. On matched printed/current
events the score differences disagree 29 times, with net +37 runs in
the validated current data. For example:

| Game ID | Event ID | Event | Printed run delta | Current |
|---|---:|---|---:|---:|
| ATL202307180 | 20 | K+WP.2-H(E2/TH)(NR);B-3 | 0 | 1 |
| ATL202305050 | 53 | FC/SH/BG1S-.2-H(NR);1-3;B-2(E1/TH) | 0 | 1 |
| ATL202304270 | 42 | FC4/G4M.3-H;2-3;1X2(4E6);B-1 | 0 | 1 |
| ATL202304060 | 72 | S1/BG25-.3-H;B-3(E1/TH) | 0 | 1 |

These are direct differences in reported score increments on the same
event notation, not inferred from a team total. NR indicates no RBI,
not no run. Some other examples have no NR modifier, so that modifier
alone cannot explain the old undercount.

## Exact decomposition

For every comparable cell, let T be its published table value, L the
value reconstructed from extracted printed ledger blocks, L_m and C_m
the printed and current contributions of matched events, and C the
validated current value. Then

    C - T = (L - T) + (C_m - L_m) + ((C - C_m) - (L - L_m)).

The three terms quantify table-to-ledger differences, differences on
matched records, and the residual contribution of unmatched or ambiguous
records. This identity is checked per cell. It is an accounting
decomposition, not a proof that every nonzero term has a unique cause.

For the run-count cells, summing over both defensive sides and all
30 home clubs gives:

| Component | Net additional runs |
|---|---:|
| Printed ledger minus published table | 71 |
| Current matched events minus printed matched events | 37 |
| Unmatched/ambiguous net residual | 1 |
| Total current minus published | 109 |

The first component can reflect inconsistent published summaries,
manual changes, mixed statistical definitions or residual extraction
defects. The second includes allocation changes due to wrong side
labels in individual cells, but the net over all clubs and sides
is not affected by side reallocation. The third is a residual, not a
verified Retrosheet revision.

Among the 251 different cells:

| Evidence category | Cells |
|---|---:|
| Matched-event change only | 128 |
| Printed-table vs extracted ledger only | 86 |
| Both | 35 |
| Table-ledger and unmatched/ambiguous | 2 |

Thus 249 of the 251 differing cells have zero net unmatched contribution.
This does not establish that all their historical causes are uniquely
known, nor that unmatched records cannot cancel.

## Reproduction

Run the M1-validated export for 2023 as in M2A-REPRODUCTION.md. Then:

    python3 -m unittest discover -s tests -p 'test_m2a*.py' -v
    python3 reproduce_2023.py MLB-team-error-analysis-2023_2024-11-21.pdf results/2023 audit
    python3 reconcile_2023.py MLB-team-error-analysis-2023_2024-11-21.pdf results/2023 reconciliation

The output includes cell_reconciliation.csv, matched_events.csv,
unmatched_printed.csv, unmatched_current.csv, ambiguous_keys.csv and
reconciliation.json. Each unexplained record remains available for
manual investigation. Use a fresh output directory on each rerun.

## Acceptance and limitations

The initial numerical reconciliation is reproducible and every compared
cell has an explicit decomposition. The source-level uncertainties are
preserved, not forced into agreement. The current validated counts
are the baseline for the new edition. The original archived Retrosheet
release used in 2024 was not supplied, so no specific discrepancy
is claimed to be a subsequent Retrosheet correction without further
evidence. The remaining three ledger warnings and ambiguous/unmatched
records do not invalidate the independently validated current data.

M2b can use the current data as a corrected baseline while retaining
this audit as provenance. Before publishing a detailed errata list,
inspect the remaining printed blocks and, if available, retrieve the
original event archives and logs to refine attribution.
