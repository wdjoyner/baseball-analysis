#!/usr/bin/env python3
"""Audit published 2023 tables against the M1-validated error exports.

Copyright David Joyner, 2026. Modified BSD license, see README.
The source PDF is immutable. Only printed cells are compared; an absent
cell is never treated as zero. No SageMath or statistical dependencies.
"""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess

from export_errors import POSITIONS, STATES, MEASURES, write_csv

POS_NAMES = ["pitcher", "catcher", "1st baseman", "2nd baseman",
             "3rd baseman", "shortstop", "left fielder", "center fielder",
             "right fielder"]
GROUPS = ["bases empty", "(lone) runner on 1st", "(lone) runner on 2nd",
          "(lone) runner on 3rd", "two runners on base", "bases loaded"]
STATE_FIELDS = ("outs", "on_first", "on_second", "on_third")
TOTAL_PATTERNS = {
    ("visitor", "error_count"): r"Errors by vt:",
    ("home", "error_count"): r"Errors by ht:",
    ("visitor", "runs"): r"Runs by ht (?:because of errors|while an error) by vt:",
    ("home", "runs"): r"Runs by vt (?:because of errors|while error) by ht:",
}


def base_group(state):
    _, first, second, third = state
    n = first + second + third
    return GROUPS[0 if n == 0 else 4 if n == 2 else 5 if n == 3
                  else 1 if first else 2 if second else 3]


def rows(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def extract_published(text):
    """Return (chapter, team, side, metric, category, value) for printed cells.

    Layout-specific extraction for the fixed 2024-11-21 PDF only. Table
    headings establish column order; partial state tables stay partial.
    """
    chapters = re.split(r"(?m)^[ \t\f]*Chapter[ \t]+(\d+)[ \t]*$", text)
    cells = {}
    teams = {}
    issues = []

    def record(ch, team, side, metric, cat, value):
        key = (ch, team, side, metric, cat)
        if key in cells:
            issues.append(f"{team}: repeated printed cell {key[2:]}")
            return
        cells[key] = value

    for i in range(1, len(chapters), 2):
        ch = int(chapters[i])
        if not 4 <= ch <= 33:
            continue
        body = chapters[i+1]
        m = re.search(r"(?m)^\s*[^\n]+\(([A-Z]{3})\)\s*$", body)
        if not m:
            issues.append(f"Chapter {ch}: missing team heading")
            continue
        team = m.group(1)
        teams[team] = ch
        # Stop at the numbered game-by-game section, not a running header.
        section = re.split(rf"(?im)^\s*{ch}\.2\s+Game-by-game totals\s*$",
                           body, maxsplit=1)[0]
        for (side, metric), label in TOTAL_PATTERNS.items():
            # PHI and SFN include two additional RBI/no-RBI columns.
            m = re.search(rf"(?im)^[ \t]*{label}[ \t]*(\d+)"
                          r"(?:[ \t]+(?:\d+|-)[ \t]+(?:\d+|-))?[ \t]*$",
                          section)
            if m:
                record(ch, team, side, metric, "", int(m.group(1)))
            else:
                issues.append(f"{team}: missing {label}")

        # Explicit order: some chapters reverse the printed columns.
        for metric, header, labels in [
            ("position", r"Errors by position", POS_NAMES),
            ("base_group", r"Errors by state", GROUPS),
        ]:
            head = re.search(rf"(?im)^\s*{header}\s+(vt|ht)\s+(vt|ht)\b[^\n]*$",
                             section)
            if not head:
                # Chapter 17 explicitly jumps from run conversion to state
                # totals; no position table exists in the printed section.
                if (ch, team, metric) != (17, "LAN", "position"):
                    issues.append(f"{team}: absent/unrecognized {metric} table")
                continue
            order = ["visitor" if x.lower() == "vt" else "home"
                     for x in head.groups()]
            if len(set(order)) != 2:
                issues.append(f"{team}: invalid {metric} column order")
                continue
            for j, label in enumerate(labels):
                prefix = (r"(?:errors due to|to)\s+" if metric == "position"
                          else "")
                m = re.search(rf"(?im)^\s*{prefix}{re.escape(label)}\s*:?\s+"
                              rf"(\d+)\s+(\d+)(?:\s+\d+)?\s*$",
                              section[head.end():])
                if m:
                    cat = POSITIONS[j+1] if metric == "position" else label
                    for side, value in zip(order, m.groups()):
                        record(ch, team, side, metric, cat, int(value))
                else:
                    issues.append(f"{team}: missing {metric} row {label}")

        # The printed frequency tables show selected states, usually home
        # first, then visitor. Infer the side from the preceding prose, not
        # from row order, and flag ambiguous tables instead of guessing.
        header = re.compile(r"(?im)^\s*state\s+frequency(?:,\s*(vt|ht))?\s+percentage\s*$")
        state_re = re.compile(r"(?m)^\s*\(([012]),\s*([01]),\s*([01]),\s*([01])\)"
                              r"\s+(\d+)\s+[^\n]*$")
        previous_end = 0
        for h in header.finditer(section):
            context = section[max(previous_end, h.start()-700):h.start()]
            explicit = h.group(1)
            if explicit:
                side = "visitor" if explicit.lower() == "vt" else "home"
            elif re.search(r"(?i)visiting\s+team", context):
                side = "visitor"
            elif re.search(r"(?i)(?:errors|states)\s+(?:by|for)\b", context):
                side = "home"
            else:
                issues.append(f"{team}: unidentified state-frequency table")
                previous_end = h.end()
                continue
            # Stop at next paragraph after first contiguous block of rows;
            # running headers may interrupt the block.
            tail = section[h.end():]
            matches = list(state_re.finditer(tail))
            end = h.end()
            for k, m in enumerate(matches):
                gap = tail[(matches[k-1].end() if k else 0):m.start()]
                if re.search(r"[a-z]{3,}", gap):
                    break
                state = ",".join(m.groups()[:4])
                record(ch, team, side, "state", state, int(m.group(5)))
                end = h.end()+m.end()
            previous_end = end
    if len(teams) != 30 or set(teams.values()) != set(range(4,34)):
        raise ValueError(f"Expected 30 team chapters, got {teams}")
    return cells, issues


def reconstruct(directory):
    """Independent aggregate cross-check; counts reconstructed from detail."""
    team = defaultdict(Counter)
    state = defaultdict(Counter)
    group = defaultdict(Counter)
    pos = defaultdict(Counter)
    actual_club = Counter()
    details = rows(directory / "error_plays.csv")
    for r in details:
        key = (r["home_team"], r["fielding_side"])
        s = tuple(int(r[f]) for f in STATE_FIELDS)
        n = int(r["errors"])
        runs = int(r["runs_on_play"])
        positions = r["positions"].split(";")
        if len(positions) != n or n < 1 or s not in STATES:
            raise ValueError(f"Invalid detail: {r}")
        for c in (team[key], state[key+s], group[key+(base_group(s),)]):
            c["error_plays"] += 1
            c["errors"] += n
            c["runs_on_error_plays"] += runs
            c["scoring_error_plays"] += int(runs > 0)
        for p in positions:
            pos[key+(p,)]["errors"] += 1
        # The historical program selected the first textual E credit;
        # this diagnostic is not an official individual error count.
        m = re.search(r"E([1-9])", r["event"])
        if m:
            pos[key+(POSITIONS[int(m.group(1))],)]["first_text_credit"] += 1
        actual_club[r["fielding_team"]] += n
    teams = rows(directory / "team_summary.csv")
    states = rows(directory / "state_summary.csv")
    positions = rows(directory / "position_summary.csv")
    for r in teams + states:
        key = (r["home_team"], r["fielding_side"])
        if "outs" in r:
            key += tuple(int(r[f]) for f in STATE_FIELDS)
            c = state[key]
        else:
            c = team[key]
        for m in MEASURES[1:]:
            if int(r[m]) != c[m]:
                raise ValueError(f"Aggregate detail mismatch: {key} {m}")
        c["plays"] = int(r["plays"])
    if len(teams) != 60 or len(states) != 1440 or len(positions) != 600:
        raise ValueError("Incomplete export tables")
    for key, c in team.items():
        for m in MEASURES:
            if sum(state[key+s][m] for s in STATES) != c[m]:
                raise ValueError(f"State totals disagree with team totals: {key} {m}")
    for r in positions:
        key = (r["home_team"], r["fielding_side"], r["position"])
        if int(r["errors"]) != pos[key]["errors"]:
            raise ValueError(f"Position detail mismatch: {key}")
    return team, state, group, pos, actual_club


def compare(cells, team, state, group, pos):
    result = []
    for (ch, club, side, metric, cat), old in sorted(cells.items()):
        key = club, side
        if metric == "error_count":
            current, alternative = team[key]["error_plays"], team[key]["errors"]
        elif metric == "runs":
            current = team[key]["runs_on_error_plays"]
            alternative = ""
        elif metric == "position":
            current = pos[key+(cat,)]["errors"]
            alternative = pos[key+(cat,)]["first_text_credit"]
        else:
            c = (state[key+tuple(map(int, cat.split(",")))] if metric == "state"
                 else group[key+(cat,)])
            current, alternative = c["error_plays"], c["errors"]
        result.append([ch, club, side, metric, cat, old, current, alternative,
                       current-old, "match" if current == old else "different"])
    return result


def audit(pdf, directory, output):
    if output.exists():
        raise FileExistsError(output)
    text = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], check=True,
                          capture_output=True, text=True, encoding="utf-8").stdout
    cells, issues = extract_published(text)
    manifest = json.loads((directory / "manifest.json").read_text())
    if manifest["season"] != 2023 or not manifest.get("gamelog_sha256"):
        raise ValueError("Require the 2023 export validated against the game log")
    team, state, group, pos, clubs = reconstruct(directory)
    results = compare(cells, team, state, group, pos)
    output.mkdir(parents=True)
    write_csv(output / "published_comparison.csv",
              ["chapter","home_team","fielding_side","metric","category",
               "published","recomputed","alternative","difference","status"], results)
    write_csv(output / "team_rates.csv",
              ["home_team","fielding_side","plays","error_plays","errors",
               "runs_on_error_plays","scoring_error_plays","runs_per_error_play",
               "probability_of_scoring_on_error_play"],
              ([*k, *(c[m] for m in ["plays","error_plays","errors",
                                     "runs_on_error_plays","scoring_error_plays"]),
                c["runs_on_error_plays"]/c["error_plays"] if c["error_plays"] else "",
                c["scoring_error_plays"]/c["error_plays"] if c["error_plays"] else ""]
               for k,c in sorted(team.items())))
    write_csv(output / "state_rates.csv",
              ["home_team","fielding_side",*STATE_FIELDS,"plays","error_plays",
               "errors","runs_on_error_plays","share_of_all_plays",
               "share_of_error_plays","probability_of_error_given_state"],
              ([*k, c["plays"],c["error_plays"],c["errors"],c["runs_on_error_plays"],
                c["plays"]/team[k[:2]]["plays"] if team[k[:2]]["plays"] else "",
                c["error_plays"]/team[k[:2]]["error_plays"] if team[k[:2]]["error_plays"] else "",
                c["error_plays"]/c["plays"] if c["plays"] else ""]
               for k,c in sorted(state.items())))
    write_csv(output / "club_errors_all_games.csv", ["fielding_team","errors"],
              sorted(clubs.items()))
    summary = Counter((r[3],r[-1]) for r in results)
    by_metric = {m: {s: summary[m,s] for s in ("match","different")}
                 for m in sorted({r[3] for r in results})}
    info = {"paper_sha256": hashlib.sha256(pdf.read_bytes()).hexdigest(),
            "export_manifest_sha256": hashlib.sha256(
                (directory/"manifest.json").read_bytes()).hexdigest(),
            "games":manifest["games"], "plays":manifest["plays"],
            "error_plays":manifest["error_plays"],"errors":manifest["errors"],
            "published_cells":len(results),"comparison":by_metric,
            "extraction_issues":issues}
    (output/"audit.json").write_text(json.dumps(info,indent=2)+"\n")
    print(json.dumps(info, indent=2))
    print("TEAM TOTAL DISCREPANCIES (published, recomputed, alternative):")
    for r in results:
        if r[3] in ("error_count","runs") and r[-1] == "different":
            print(r[1],r[2],r[3],*r[5:8])
    return info


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pdf", type=Path)
    p.add_argument("exports", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    audit(a.pdf,a.exports,a.output)
