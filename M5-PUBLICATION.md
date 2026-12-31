# M5 — Publication and archival release

## Editorial status

The release candidate is version 2.0.0 of the second edition, by David
Joyner. It incorporates the merged, referee-revised Draft 3 (PR #12).
The title pages now identify the version rather than an internal draft.
The proposed AI contribution acknowledgment is retained; the byline
remains David Joyner. The final release must be approved by the author.

The repository does not currently declare a repository-wide license
as detected by GitHub. M5 does not grant a new license or override
rights notices in individual files. In particular, public availability
is not the same as an open-source license. Before publishing, decide
whether to keep existing rights or explicitly license the author's
original text and code (possibly under different terms). Retrosheet
data and third-party code are not relicensed by that decision.

The information used here was obtained free of charge from and is
copyrighted by Retrosheet. Interested parties may contact Retrosheet
at 20 Sunset Rd., Newark, DE 19711.
Source and terms: https://www.retrosheet.org/gamenew.htm

## Reproduction and packaging

The release workflow retrieves the M2c and M4b validated archives
from successful runs 52976103224 and 52988613504, respectively.
It verifies the GitHub artifact SHA-256 digests before unpacking,
then invokes the existing book generator, runs the unit tests, and
compiles both publication PDFs three times. It rejects undefined
citations/references and overfull boxes. The release package has
the two PDFs, a source archive with the generated LaTeX fragments,
the two evidence archives, and SHA-256 checksums.

The evidence archives preserve the exact analytical inputs to the
publication generator; the underlying raw Retrosheet event files
are obtained separately and the source hashes are in the manifests.
A new Retrosheet release may change historical records. See
M4D-MANUSCRIPT.md for the complete pipeline.

The source archive can be unpacked and compiled without rerunning
the analytics:

    cd publication
    pdflatex -interaction=nonstopmode -halt-on-error book.tex
    pdflatex -interaction=nonstopmode -halt-on-error book.tex
    pdflatex -interaction=nonstopmode -halt-on-error book-team-supplement.tex
    pdflatex -interaction=nonstopmode -halt-on-error book-team-supplement.tex

A third pass may be required for references. See the repository
for code and full computational validation instructions.

## GitHub release

The M5 workflow builds a release candidate on the M5 branch and
pull request, with read-only repository permissions. After the
PR is merged, run "M5 publication release" manually from main and
select create_draft=true. The workflow builds from that exact
commit and creates a draft GitHub release tagged v2.0.0 with the
five checked files. It refuses to overwrite an existing release
or tag. The author must review the draft and click Publish release.

If automated draft creation is unavailable, download the successful
M5 package artifact, unpack it, then use Releases > Draft a new
release. Choose v2.0.0 and the exact validated main commit as target,
attach the five files, and use RELEASE-NOTES.md as the description.

## Zenodo

Recommended: a manual book deposit at https://zenodo.org/uploads/new
because the principal object is the book with PDFs and companion
material, not just a GitHub source snapshot. Upload the two PDFs
and the source/evidence ZIPs and checksum file. Set the resource
type to Publication / Book, creator David Joyner, edition 2,
version 2.0.0, and actual publication date. Use the title and
abstract in CITATION.cff and the release URL as a related identifier.
Select the rights terms explicitly (Zenodo defaults to CC BY 4.0;
do not accept that default without the author's approval).
For mixed-rights files, describe their separate terms. Reserve a DOI
if desired, save a draft, review the metadata, then publish.
The DOI is registered only upon publication.

An optional separate software archive can be created using Zenodo's
GitHub integration, but it is not necessary for the book deposit.
Do not create two records for the same object without clarifying
their distinct purpose. Add the real DOI to citation metadata and
the repository after registration, not a placeholder DOI.

Official instructions:
- https://help.zenodo.org/docs/deposit/create-new-upload/
- https://help.zenodo.org/docs/deposit/describe-records/licenses/
- https://help.zenodo.org/docs/deposit/describe-records/reserve-doi/
- https://help.zenodo.org/docs/vcs/enable-repository/

The release and archive are not claimed to have been published
until their public records exist.
