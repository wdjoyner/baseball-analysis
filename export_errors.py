#!/usr/bin/env python3
"""Export regular-season error statistics from Retrosheet via Chadwick.

Copyright David Joyner, 2024-2026. Modified BSD license (see README).
No SageMath dependency. See REFRESH.md for scope and definitions.
"""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile

# Standard fields followed by extended fields, in numerical order.
FIELDS = "0,1,2,3,4,8,9,26,27,28,29,40,51,52,53,54,55,56,57,96"
EXTENDED = "0,1,2,14,45,55"
STATES = [(o, b1, b2, b3) for b3 in range(2) for b2 in range(2)
          for b1 in range(2) for o in range(3)]
POSITIONS = ["unknown", "P", "C", "1B", "2B", "3B", "SS", "LF", "CF", "RF"]
MEASURES = ["plays", "error_plays", "errors", "runs_on_error_plays"]


def chadwick(program, args, directory):
    result = subprocess.run([program, *args], cwd=directory, check=True,
                            capture_output=True, text=True, encoding="latin-1")
    return csv.reader(io.StringIO(result.stdout))


def decode(row):
    (gid, away, inning, bat, outs, vs, hs, r1, r2, r3, event, play_outs,
     nerr, p1, t1, p2, t2, p3, t3, event_id,
     home, batting, fielding, end_bases, runs, later_runs) = row
    bat, outs, nerr, runs = map(int, (bat, outs, nerr, runs))
    if (bat not in (0, 1) or outs not in range(3) or not 0 <= nerr <= 3
            or not 0 <= runs <= 4 or not 0 <= int(end_bases) <= 7
            or not 0 <= int(play_outs) <= 3 or int(later_runs) < 0):
        raise ValueError("Invalid state/error count: " + repr(row))
    if (batting, fielding) != ((home, away) if bat else (away, home)):
        raise ValueError("Team attribution mismatch: " + repr(row))
    credits = [(int(p or 0), t) for p, t in
               [(p1, t1), (p2, t2), (p3, t3)][:nerr]]
    if any(p not in range(10) for p, _ in credits):
        raise ValueError("Unknown position code: " + repr(row))
    state = (outs, int(bool(r1)), int(bool(r2)), int(bool(r3)))
    return dict(game_id=gid, event_id=int(event_id), home_team=home,
                away_team=away, batting_team=batting, fielding_team=fielding,
                fielding_side="visitor" if bat else "home", inning=int(inning),
                state=state, visitor_score=int(vs), home_score=int(hs),
                event=event, outs_on_play=int(play_outs),
                end_base_mask=int(end_bases), runs=runs,
                later_half_inning_runs=int(later_runs), credits=credits)


def add(counter, play):
    nerr = len(play["credits"])
    counter["plays"] += 1
    counter["error_plays"] += bool(nerr)
    counter["errors"] += nerr
    counter["runs_on_error_plays"] += play["runs"] if nerr else 0


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(fields)
        writer.writerows(rows)


def metrics(counts):
    return [counts[m] for m in MEASURES] + [
        counts["error_plays"] / counts["plays"] if counts["plays"] else ""]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_gamelog(path):
    """Retrosheet's separate regular-season game log; fields are 1-based
    in glfields.txt: date 1, game number 2, home team 7, scores 10-11,
    visitor errors 46, home errors 74.
    """
    games = {}
    with path.open(encoding="latin-1", newline="") as handle:
        for row in csv.reader(handle):
            if not row:
                continue
            gid = row[6] + row[0] + row[1]
            if gid in games:
                raise ValueError("Duplicate game-log ID: " + gid)
            games[gid] = tuple(int(row[i]) for i in (9, 10, 45, 73))
    return games


def compare_game_totals(observed, reference, label):
    if set(observed) != set(reference):
        raise ValueError(f"{label}: game coverage mismatch; "
                         f"missing {sorted(set(reference)-set(observed))[:10]}, "
                         f"extra {sorted(set(observed)-set(reference))[:10]}")
    for gid, expected in reference.items():
        if observed[gid] != expected:
            raise ValueError(f"{label}: {gid}: {observed[gid]} != {expected}")


def export(season, directory, output, gamelog=None):
    directory = directory.resolve()
    files = sorted([*directory.glob(f"{season}*.EVA"),
                    *directory.glob(f"{season}*.EVN")])
    if len(files) != 30 or len({p.name[4:7] for p in files}) != 30:
        raise ValueError("Expected 30 distinct AL/NL event files for a modern season")
    if not (directory / f"TEAM{season}").is_file():
        raise ValueError("TEAM season file missing; unpack the complete archive")
    if not list(directory.glob("*.ROS")):
        raise ValueError("Roster files missing; unpack the complete archive")
    names = [p.name for p in files]
    raw_ids = []
    for p in files:
        with p.open(encoding="latin-1") as f:
            raw_ids.extend(line.strip()[3:] for line in f if line.startswith("id,"))
    if not raw_ids or len(raw_ids) != len(set(raw_ids)):
        raise ValueError("No games or duplicate game IDs in source files")
    games = {}
    for gid, av, hm, ae, he in chadwick(
            "cwgame", ["-y", str(season), "-f", "0,34,35,38,39", *names], directory):
        if gid in games:
            raise ValueError("Duplicate cwgame ID: " + gid)
        games[gid] = tuple(map(int, (av, hm, ae, he)))
    if set(raw_ids) != set(games):
        raise ValueError("Raw event-file and cwgame game IDs disagree")

    if gamelog is not None:
        compare_game_totals(games, read_gamelog(Path(gamelog)), "Retrosheet game log")

    states = defaultdict(Counter)
    positions = Counter()
    totals = defaultdict(Counter)
    per_game = defaultdict(Counter)
    seen = set()
    detail = []
    for row in chadwick("cwevent", ["-y", str(season), "-f", FIELDS,
                                   "-x", EXTENDED, *names], directory):
        p = decode(row)
        gid, event_id = p["game_id"], p["event_id"]
        if gid not in games or (gid, event_id) in seen:
            raise ValueError("Unexpected/duplicate play: " + repr((gid, event_id)))
        seen.add((gid, event_id))
        side = p["fielding_side"]
        key = (p["home_team"], side)
        add(totals[key], p)
        add(states[key + p["state"]], p)
        per_game[gid][side + "_errors"] += len(p["credits"])
        per_game[gid]["home_runs" if side == "visitor" else "visitor_runs"] += p["runs"]
        for pos, _ in p["credits"]:
            positions[key + (pos,)] += 1
        if p["credits"]:
            detail.append([season, gid, event_id, p["home_team"], p["away_team"],
                           p["batting_team"], p["fielding_team"], side, p["inning"],
                           *p["state"], p["visitor_score"], p["home_score"], p["event"],
                           p["outs_on_play"], p["end_base_mask"], p["runs"],
                           p["later_half_inning_runs"], len(p["credits"]),
                           ";".join(POSITIONS[pos] for pos, _ in p["credits"]),
                           ";".join(t for _, t in p["credits"])])
    if len(totals) != 60:
        raise ValueError("Expected both fielding sides for all 30 home clubs")
    if set(per_game) != set(games):
        raise ValueError("cwevent omitted games")
    for gid, expected in games.items():
        c = per_game[gid]
        observed = tuple(c[k] for k in ("visitor_runs", "home_runs",
                                        "visitor_errors", "home_errors"))
        if observed != expected:
            raise ValueError(f"{gid}: event totals {observed} != cwgame {expected}")

    # Do not mix a failed run or stale results with a successful run.
    output = output.resolve()
    if output.exists():
        raise FileExistsError(f"{output} already exists; choose a new output folder")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".error-export-", dir=output.parent) as tmp:
        dest = Path(tmp) / "results"
        dest.mkdir()
        key_fields = ["season", "home_team", "fielding_side"]
        state_fields = ["outs", "on_first", "on_second", "on_third"]
        measure_fields = MEASURES + ["error_play_rate"]
        write_csv(dest / "team_summary.csv", key_fields + measure_fields,
                  ([season, *key, *metrics(totals[key])] for key in sorted(totals)))
        write_csv(dest / "state_summary.csv", key_fields + state_fields + measure_fields,
                  ([season, *key, *state, *metrics(states[key + state])]
                   for key in sorted(totals) for state in STATES))
        write_csv(dest / "position_summary.csv", key_fields + ["position", "errors"],
                  ([season, *key, POSITIONS[pos], positions[key + (pos,)]]
                   for key in sorted(totals) for pos in range(10)))
        write_csv(dest / "error_plays.csv",
                  ["season", "game_id", "event_id", "home_team", "away_team",
                   "batting_team", "fielding_team", "fielding_side", "inning",
                   *state_fields, "visitor_score", "home_score", "event",
                   "outs_on_play", "end_base_mask", "runs_on_play",
                   "later_half_inning_runs", "errors", "positions", "error_types"],
                  detail)
        manifest = dict(season=season, games=len(games), plays=len(seen),
                        error_plays=len(detail),
                        errors=sum(c["errors"] for c in totals.values()),
                        validation=("cwevent vs cwgame runs and errors, every game" +
                                    ("; cwgame vs Retrosheet game log" if gamelog else "")),
                        gamelog_sha256=sha256(Path(gamelog)) if gamelog else None,
                        data_credit="The information used here was obtained free of charge from and is copyrighted by Retrosheet. Interested parties may contact Retrosheet at www.retrosheet.org.",
                        input_sha256={p.name: sha256(p) for p in
                                      files + sorted(directory.glob("*.ROS")) +
                                      [directory / f"TEAM{season}"]})
        (dest / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                             encoding="utf-8")
        dest.rename(output)
    print(f"{season}: {len(games)} games, {len(seen)} plays, {len(detail)} error plays")
    print(f"Validated game totals; results in {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("season", type=int)
    parser.add_argument("events", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--gamelog", type=Path, help="Retrosheet GLyyyy.TXT for independent game totals")
    args = parser.parse_args()
    export(args.season, args.events, args.output, args.gamelog)


if __name__ == "__main__":
    main()
