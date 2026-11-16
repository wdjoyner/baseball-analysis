"""
Checks the game states computed by baseball_retrosheet.sage against the
Chadwick tools (cwevent, cwgame), play by play, for a whole season.

For every play in every game, the state *before* the play
(outs, runners on 1st/2nd/3rd, inning, visiting score, home score, team at bat)
computed by event_file_to_game_states must equal the state Chadwick reports.
The final score of every game is checked too.

Requirements:
  * SageMath
  * Chadwick (https://github.com/chadwickbureau/chadwick); cwevent and cwgame
    must be on your PATH (or pass cwevent_dir=...).
  * A directory with Retrosheet event files for the season
    (e.g. 2025BAL.EVA, ...) plus the TEAM2025 and *.ROS roster files that
    come with them.

Usage, from the top of the repository:
    sage tests/check_against_chadwick.sage 2025 /path/to/events
    sage tests/check_against_chadwick.sage 2025 /path/to/events --postseason

or, inside a Sage session where baseball_retrosheet.sage is loaded:
    sage: load("tests/check_against_chadwick.sage")
    sage: check_season(2025, "/path/to/events/")

It prints a summary and the first mismatch (if any) in each game, and
returns the number of games with a problem (0 means everything agrees).
"""

import csv, glob, io, os, subprocess, sys, tempfile, contextlib, collections

def _chadwick(prog, args, events_dir, cwevent_dir = None):
    exe = os.path.join(cwevent_dir, prog) if cwevent_dir else prog
    out = subprocess.run([exe] + args, cwd = events_dir, capture_output = True, text = True)
    if out.returncode != 0:
        raise RuntimeError(prog + " failed: " + out.stderr[-500:])
    return list(csv.reader(io.StringIO(out.stdout)))

def check_season(season, events_dir, postseason = False, cwevent_dir = None, max_report = 20):
    """
    Compares event_file_to_game_states with Chadwick for every game in the
    season's event files in events_dir. See the top of this file.

    EXAMPLES:
        sage: check_season(2025, "/home/wdj/baseball/retrosheet-databases/events/")
         season 2025 (regular season): 2430 games, 189311 plays
         all plays agree with Chadwick in 2430 games; 0 games with a problem
         0
    """
    events_dir = os.path.abspath(os.path.expanduser(events_dir))
    patterns = ["%s*.EVE" % season] if postseason else ["%s*.EVA" % season, "%s*.EVN" % season]
    files = sorted(sum([glob.glob(os.path.join(events_dir, p)) for p in patterns], []))
    if postseason:
        files = [f for f in files if not os.path.basename(f).startswith("%sAS" % season)]
    if len(files) == 0:
        print("No event files for", season, "in", events_dir)
        return -1
    names = [os.path.basename(f) for f in files]
    ## Chadwick: state before every (non-NP) play, and the final scores
    rows = _chadwick("cwevent", ["-y", str(season), "-f", "0,2,3,4,8,9,26,27,28,29"] + names,
                     events_dir, cwevent_dir)
    expected = collections.defaultdict(list)
    for r in rows:
        gid, inn, bat, outs, vs, hs, b1, b2, b3, ev = r
        expected[gid].append(((int(outs), int(b1 != ""), int(b2 != ""), int(b3 != ""),
                               int(inn), int(vs), int(hs), int(bat)), ev))
    finals = {}
    for r in _chadwick("cwgame", ["-y", str(season), "-f", "0,34,35"] + names, events_dir, cwevent_dir):
        finals[r[0]] = (int(r[1]), int(r[2]))
    ## split the season files into single-game files
    tmp = tempfile.mkdtemp(prefix = "chadwick_check_")
    games = []
    for fn in files:
        cur = None
        g = None
        for line in open(fn):
            if line.startswith("id,"):
                if g: g.close()
                cur = line.strip()[3:]
                games.append(cur)
                g = open(os.path.join(tmp, cur + ".txt"), "w")
            if g: g.write(line.rstrip("\r\n") + "\n")
        if g: g.close()
    problems = []
    nplays = 0
    for gid in games:
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                L = event_file_to_game_states(os.path.join(tmp, gid + ".txt"))
        except Exception as e:
            problems.append((gid, "raised " + repr(e)))
            continue
        before = []
        htbf = "info,htbf,true" in open(os.path.join(tmp, gid + ".txt")).read()
        prev = (0,0,0,0,1,0,0,1) if htbf else (0,0,0,0,1,0,0,0)
        for rec, st in L:
            if rec.startswith("play"):
                before.append((prev, rec))
            prev = tuple(int(x) for x in st)
        exp = expected[gid]
        nplays = nplays + len(exp)
        msg = None
        for k in range(min(len(before), len(exp))):
            if before[k][0] != exp[k][0]:
                after = before[k-1][1] if k > 0 else "(start of game)"
                msg = "after %s: computed %s, Chadwick %s" % (after, before[k][0], exp[k][0])
                break
        if msg is None and len(before) != len(exp):
            msg = "%d plays, Chadwick has %d" % (len(before), len(exp))
        if msg is None and gid in finals and tuple(prev[5:7]) != finals[gid]:
            msg = "final score %s, Chadwick %s" % (prev[5:7], finals[gid])
        if msg:
            problems.append((gid, msg))
    for x in os.listdir(tmp):
        os.remove(os.path.join(tmp, x))
    os.rmdir(tmp)
    print(" season %s (%s): %d games, %d plays" % (season, "postseason" if postseason else "regular season",
                                                   len(games), nplays))
    print(" all plays agree with Chadwick in %d games; %d games with a problem" % (len(games) - len(problems),
                                                                                  len(problems)))
    for gid, msg in problems[:max_report]:
        print("  ", gid, msg)
    return len(problems)

if __name__ == "__main__" and "check_against_chadwick" in sys.argv[0] and len(sys.argv) > 2:
    here = os.path.dirname(os.path.abspath(sys.argv[0]))
    from sage.repl.load import load as sage_load
    sage_load(os.path.join(here, "..", "baseball_retrosheet.sage"), globals())
    n = check_season(int(sys.argv[1]), sys.argv[2], postseason = ("--postseason" in sys.argv))
    sys.exit(int(1 if n != 0 else 0))   ## int(): Sage would make 0 a Sage Integer
