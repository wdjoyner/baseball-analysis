#!/usr/bin/env python3
"""Package the validated book and exact analytical inputs; never publish."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import zipfile

VERSION="2.0.0"
BASE="Mathematics-of-Baseball-Errors"
DIGESTS={
    "m2c":"7a87b192786776d36ff83228557869f827970e79905236a36e6c1b9f96ad7617",
    "m4b":"fc3158a9b5818dbc2ae42d179d62b81c59ae6da633f3d40c1a74c8f574453dcd",
}
NOTICE=("The information used here was obtained free of charge from and is "
        "copyrighted by Retrosheet. Interested parties may contact Retrosheet "
        "at 20 Sunset Rd., Newark, DE 19711.\n"
        "https://www.retrosheet.org/gamenew.htm\n"
        "No new license is granted by this package. Third-party rights are retained.\n")

def digest(p):
    with p.open("rb") as handle:
        return hashlib.file_digest(handle,"sha256").hexdigest()

def package(root,m2,m4,out,revision):
    root,m2,m4,out=map(Path,(root,m2,m4,out))
    if not re.fullmatch("[0-9a-f]{40}",revision):
        raise ValueError("Expected full source commit SHA")
    for key,p in (("m2c",m2),("m4b",m4)):
        if digest(p)!=DIGESTS[key]:
            raise ValueError(f"Unexpected analytical archive: {key}")
    pub=root/"publication"
    if len(list((pub/"generated/teams").glob("*.tex")))!=120:
        raise ValueError("Incomplete team fragments")
    for name in ("book","book-team-supplement"):
        text=(pub/f"{name}.log").read_text(errors="replace")
        if re.search(r"Overfull \\[hv]box|undefined references|undefined citations|Citation .* undefined|Undefined control sequence|destination with the same identifier",text):
            raise ValueError(f"Failed final TeX log gate: {name}")
        if not (pub/f"{name}.pdf").read_bytes().startswith(b"%PDF-"):
            raise ValueError(f"Invalid PDF: {name}")
    out.mkdir(parents=True,exist_ok=False)
    for source,label in (("book",""),("book-team-supplement","-team-supplement")):
        shutil.copyfile(pub/f"{source}.pdf",out/f"{BASE}{label}-v{VERSION}.pdf")
    meta={"version":VERSION,"source_commit":revision,"input_artifacts":{
        "m2c":{"run":52976103224,"id":18334383545,"sha256":DIGESTS["m2c"]},
        "m4b":{"run":52988613504,"id":18339507488,"sha256":DIGESTS["m4b"]}}}
    with zipfile.ZipFile(out/f"{BASE}-source-v{VERSION}.zip","w",zipfile.ZIP_DEFLATED) as z:
        for p in sorted(pub.rglob("*")):
            if p.is_file() and p.suffix in (".tex",".py",".json"):
                z.write(p,p.relative_to(root))
        for name in ("notes/m4a-bibliography.tex","M5-PUBLICATION.md","RELEASE-NOTES.md",
                     "CITATION.cff","M4D-MANUSCRIPT.md","M5A-FOUNDATIONS.md",
                     "notes/m5b-revision-log.tex","notes/historical-reconciliation.tex"):
            z.write(root/name,name)
        z.writestr("RELEASE-PROVENANCE.json",json.dumps(meta,indent=2)+"\n")
        z.writestr("RETROSHEET-NOTICE.txt",NOTICE)
    with zipfile.ZipFile(out/f"{BASE}-evidence-v{VERSION}.zip","w",zipfile.ZIP_STORED) as z:
        z.write(m2,"m2c-validated.zip")
        z.write(m4,"m4b-validated.zip")
        z.writestr("RELEASE-PROVENANCE.json",json.dumps(meta,indent=2)+"\n")
        z.writestr("RETROSHEET-NOTICE.txt",NOTICE)
    (out/"SHA256SUMS.txt").write_text("".join(f"{digest(p)}  {p.name}\n" for p in sorted(out.iterdir())))
    for p in sorted(out.iterdir()):
        print(p.name,p.stat().st_size)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("root","m2","m4","output"):
        p.add_argument(key,type=Path)
    p.add_argument("revision")
    a=p.parse_args()
    package(a.root,a.m2,a.m4,a.output,a.revision)
