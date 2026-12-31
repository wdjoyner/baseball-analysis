#!/usr/bin/env python3
"""Independent M4c descriptive check of an M4b workflow artifact (ZIP)."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import zipfile


def audit(archive):
    results = {}
    with zipfile.ZipFile(archive) as z:
        manifest = json.loads(z.read("robustness/manifest.json"))
        for item in sorted(manifest["inputs"], key=lambda x: x["season"]):
            year = item["season"]
            path = f"robustness-input/{year}/events.csv"
            data = z.read(path)
            if hashlib.sha256(data).hexdigest() != item["events_sha256"]:
                raise ValueError(f"Input hash mismatch: {path}")
            counts = {"half_innings": 0, "runs": 0, "plays": 0,
                      "arrival": {"error": [0, 0], "nonerror": [0, 0]}}
            last = None
            key = None
            seen = set()
            for row in csv.DictReader(io.StringIO(data.decode("utf-8"))):
                if row["re_eligible"] != "1":
                    continue
                k = tuple(row[f] for f in ("game", "inning", "bat"))
                if k != key:
                    if last is not None and last["t"] != "24":
                        raise ValueError("Incomplete eligible half-inning")
                    if k in seen or row["s"] != "0" or not 1 <= int(row["inning"]) <= 9:
                        raise ValueError("Invalid eligible half-inning start")
                    seen.add(k)
                    counts["half_innings"] += 1
                    key, last = k, None
                if last is not None:
                    if last["t"] != row["s"] or int(last["event"]) >= int(row["event"]):
                        raise ValueError("Invalid adjacent event states or order")
                    if last["s"] == "0" and row["s"] == "1":
                        if last["runs"] != "0":
                            raise ValueError("Unexpected runs on selected arrival")
                        label = "error" if int(last["errors"]) else "nonerror"
                        counts["arrival"][label][0] += 1
                        counts["arrival"][label][1] += int(row["runs"]) + int(row["later"])
                counts["plays"] += 1
                counts["runs"] += int(row["runs"])
                last = row
            if last is None or last["t"] != "24":
                raise ValueError("Missing complete final half-inning")
            results[str(year)] = counts
        pooled = {k: sum(c[k] for c in results.values())
                  for k in ("half_innings", "runs", "plays")}
        pooled["arrival"] = {
            label: [sum(c["arrival"][label][i] for c in results.values()) for i in (0, 1)]
            for label in ("error", "nonerror")
        }
        state_zero = next(r for r in manifest["pooled_re"] if r[1] == 0)
        fitted = pooled["runs"] / pooled["half_innings"]
        if not math.isclose(fitted, state_zero[5], rel_tol=0, abs_tol=1e-12):
            raise ValueError("Initial fitted Markov potential disagrees with flow identity")
        if pooled["plays"] != sum(r[2] for r in manifest["pooled_re24"]):
            raise ValueError("Eligible event total mismatch")
        return {"seasons": results, "pooled": pooled,
                "fitted_initial": fitted, "observed_initial": state_zero[4],
                "arrival_mean": {k: v[1]/v[0] for k, v in pooled["arrival"].items()}}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    args = p.parse_args()
    print(json.dumps(audit(args.archive), indent=2))
