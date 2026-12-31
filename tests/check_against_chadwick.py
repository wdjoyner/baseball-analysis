"""Validate every regular-season game state against Chadwick (no SageMath).

Run: python3 tests/check_against_chadwick.py 2026 data/2026/events
Optional --postseason checks EVE files instead.
"""
import argparse
from collections import defaultdict
import csv
import io
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from retrosheet_states import event_file_to_game_states


def chadwick(program, args, directory, cwevent_dir=None):
    exe = str(Path(cwevent_dir).resolve() / program) if cwevent_dir else program
    result = subprocess.run([exe, *args], cwd=directory, check=True,
                            capture_output=True, text=True, encoding="latin-1")
    return list(csv.reader(io.StringIO(result.stdout)))


def read_games(files):
    games = {}
    for path in files:
        gid = None
        for line in path.read_text(encoding="latin-1").splitlines():
            if line.startswith("id,"):
                gid = line[3:]
                if gid in games:
                    raise ValueError(f"Duplicate source game: {gid}")
                games[gid] = []
            if gid is not None:
                games[gid].append(line)
    if not games:
        raise ValueError("No games found")
    return games


def compare_game(lines, computed, expected, final):
    """Return first discrepancy, or None; expected rows are Chadwick events."""
    htbf = "info,htbf,true" in lines
    prev = (0, 0, 0, 0, 1, 0, 0, int(htbf))
    before = []
    for rec, state in computed:
        state = tuple(map(int, state))
        if rec.startswith("play,"):
            before.append((prev, state, rec))
        prev = state
    if len(before) != len(expected):
        return f"play count {len(before)} != {len(expected)}"
    for i, ((pre, post, rec), (ref, event, outs, runs, mask)) in enumerate(
            zip(before, expected), 1):
        if pre != ref:
            return f"play {i}: before {pre} != {ref}; {rec}"
        # Compare per-play run deltas, including the final play of a game.
        if post[5] - pre[5] != (runs if pre[7] == 0 else 0) or \
                post[6] - pre[6] != (runs if pre[7] == 1 else 0):
            return f"play {i}: run delta disagrees with Chadwick; {rec}"
        if pre[0] + outs < 3:
            if post[0] != pre[0] + outs or post[1:4] != tuple(
                    int(bool(mask & (1 << b))) for b in range(3)):
                return f"play {i}: after-state disagrees with Chadwick; {rec}"
        else:
            # The state engine resets after the third out.
            if post[:4] != (0, 0, 0, 0) or post[7] != 1 - pre[7]:
                return f"play {i}: invalid half-inning reset; {rec}"
            if post[4] != pre[4] + int(pre[7] == (0 if htbf else 1)):
                return f"play {i}: invalid inning number; {rec}"
    if prev[5:7] != final:
        return f"final score {prev[5:7]} != {final}"
    return None


def check_season(season, events_dir, postseason=False, cwevent_dir=None,
                 max_report=20):
    directory = Path(events_dir).expanduser().resolve()
    if postseason:
        files = sorted(p for p in directory.glob(f"{season}*.EVE")
                       if not p.name.startswith(f"{season}AS"))
    else:
        files = sorted([*directory.glob(f"{season}*.EVA"),
                        *directory.glob(f"{season}*.EVN")])
        if len(files) != 30 or len({p.name[4:7] for p in files}) != 30:
            raise ValueError("Expected 30 distinct regular-season team files")
    source = read_games(files)
    names = [p.name for p in files]
    expected = defaultdict(list)
    rows = chadwick("cwevent", ["-y", str(season), "-f",
                    "0,2,3,4,8,9,26,27,28,29,40", "-x", "14,45", *names],
                    directory, cwevent_dir)
    for gid, inn, bat, outs, vs, hs, b1, b2, b3, ev, play_outs, mask, runs in rows:
        state = (int(outs), int(bool(b1)), int(bool(b2)), int(bool(b3)),
                 int(inn), int(vs), int(hs), int(bat))
        expected[gid].append((state, ev, int(play_outs), int(runs), int(mask)))
    finals = {}
    for gid, vs, hs in chadwick("cwgame", ["-y", str(season), "-f",
                                 "0,34,35", *names], directory, cwevent_dir):
        if gid in finals:
            raise ValueError(f"Duplicate cwgame game: {gid}")
        finals[gid] = (int(vs), int(hs))
    for label, observed in (("cwevent", expected), ("cwgame", finals)):
        if set(observed) != set(source):
            raise ValueError(f"{label} coverage mismatch: missing "
                             f"{sorted(set(source)-set(observed))[:10]}, extra "
                             f"{sorted(set(observed)-set(source))[:10]}")
    problems = []
    with tempfile.TemporaryDirectory(prefix="chadwick_check_") as tmp:
        path = Path(tmp) / "game.txt"
        for gid, lines in source.items():
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            try:
                computed = event_file_to_game_states(str(path))
                msg = compare_game(lines, computed, expected[gid], finals[gid])
            except Exception as exc:
                msg = repr(exc)
            if msg:
                problems.append((gid, msg))
    nplays = sum(map(len, expected.values()))
    print(f"{season}: {len(source)} games, {nplays} plays; "
          f"{len(problems)} games with discrepancies")
    for gid, msg in problems[:max_report]:
        print(gid, msg)
    return len(problems)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("season", type=int)
    parser.add_argument("events_dir")
    parser.add_argument("--postseason", action="store_true")
    args = parser.parse_args()
    sys.exit(int(check_season(args.season, args.events_dir, args.postseason) != 0))
