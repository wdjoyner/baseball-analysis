#!/usr/bin/env python3
"""Reproduce the state-support and empty-base transition audit (M5a)."""
import csv
import hashlib
import io
import itertools
import json
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

SHA = "fc3158a9b5818dbc2ae42d179d62b81c59ae6da633f3d40c1a74c8f574453dcd"


def possible_pairs():
    """Relaxed runner-destination model, not a baseball rule engine."""
    pairs = set()
    for o in range(3):
        for mask in range(8):
            starts = [1] + [j for j in (1, 2, 3) if mask & (1 << (j-1))]
            # Batter enters at first or beyond, or is out. Existing
            # runners may stay, advance, score (4), or be out (-1).
            for dest in itertools.product(*[[-1, *range(j, 5)] for j in starts]):
                bases = [j for j in dest if 1 <= j <= 3]
                outs = o + dest.count(-1)
                if len(set(bases)) != len(bases) or outs > 3:
                    continue
                end = 24 if outs == 3 else 8*outs + sum(1 << (j-1) for j in bases)
                pairs.add((8*o+mask, end))
    return pairs


def audit(path):
    with Path(path).open("rb") as handle:
        if hashlib.file_digest(handle, "sha256").hexdigest() != SHA:
            raise ValueError("Unexpected M4b archive")
    allowed = possible_pairs()
    all_edges, batter_edges = set(), set()
    counts = defaultdict(Counter)
    with zipfile.ZipFile(path) as z:
        manifest = json.loads(z.read("robustness/manifest.json"))
        for item in manifest["inputs"]:
            year = str(item["season"])
            raw = z.read(f"robustness-input/{year}/events.csv")
            if hashlib.sha256(raw).hexdigest() != item["events_sha256"]:
                raise ValueError("Event digest mismatch")
            for row in csv.DictReader(io.StringIO(raw.decode("utf-8"))):
                s,t = int(row["s"]),int(row["t"])
                all_edges.add((s,t))
                if row["pa"] == "1":
                    batter_edges.add((s,t))
                groups = [year, "pooled"]
                if year == "2023" and row["home"] == "BAL":
                    groups.append("BAL2023")
                for group in groups:
                    c = counts[group]
                    c["N"] += 1
                    c["empty"] += s % 8 == 0
                    if s in (0,8,16) and t == s+8:
                        c[str(s//8)] += 1
    def summary(edges):
        return dict(nonterminal=sum(t<24 for s,t in edges),
                    terminal=sum(t==24 for s,t in edges),
                    loops=sum(s==t for s,t in edges))
    return dict(relaxed=summary(allowed), batter=summary(batter_edges),
                observed=summary(all_edges),
                batter_outside=sorted(batter_edges-allowed),
                observed_outside=sorted(all_edges-allowed),
                counts=dict(counts))


if __name__ == "__main__":
    print(json.dumps(audit(sys.argv[1]),indent=2))
