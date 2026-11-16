"""
Runs the workflow in README.md for every team in a season (or for the
teams you list), and saves the output to files instead of the screen.

For each team XXX it writes, in the folder above retrosheet_directory
(where count_states_in_error_log looks for log files):
  * errors-in-XXX-<season>-homegames_sage-log.txt
        the output of errors_in_homegames(..., verbose=True), already in LaTeX
  * transitions-XXX-<season>-homegames.txt
        the state-transition frequencies of frequency_transitions_team_season
It also splits the season's event files into single-game files in
retrosheet_directory/XXX-home_<season>/ (the folders are created as needed).

Usage, from the top of the repository:
    sage run_season.sage 2025                # all 30 teams
    sage run_season.sage 2025 BAL DET        # just these teams

or, inside a Sage session where baseball_retrosheet.sage is loaded:
    sage: load("run_season.sage")
    sage: run_season(2025, teams = ["BAL"])
"""

import io, os, sys, time, contextlib

def run_season(season, teams = None, verbose = True):
    """
    Runs frequency_transitions_team_season and errors_in_homegames for each
    team in teams (default: all teams of that season) and saves the output.
    Returns a dictionary team -> "ok" or the error message.
    """
    if teams is None:
        teams = mlb_team_names(season)
    out_dir = os.path.dirname(retrosheet_directory.rstrip("/")) + "/"   ## the folder above events/
    status = {}
    t0 = time.time()
    for team in teams:
        try:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                T = frequency_transitions_team_season(season = season, team = team,
                                                      post_season = False, save_game_files = True)
            with open(out_dir + "transitions-%s-%s-homegames.txt" % (team, season), "w") as f:
                f.write("## frequency, (state before, state after) -- %s home games, %s\n" % (team, season))
                for x in T:
                    f.write(str(x) + "\n")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                errors_in_homegames(season = season, team = team, verbose = True)
            with open(out_dir + "errors-in-%s-%s-homegames_sage-log.txt" % (team, season), "w") as f:
                f.write(buf.getvalue())
            status[team] = "ok"
        except Exception as e:
            status[team] = "%s: %s" % (type(e).__name__, e)
        if verbose:
            print(" %s %s" % (team, status[team]))
    if verbose:
        n_ok = sum(1 for v in status.values() if v == "ok")
        print("%d of %d teams done in %.0f seconds; files are in %s" % (n_ok, len(teams), time.time() - t0, out_dir))
    return status

if __name__ == "__main__" and "run_season" in sys.argv[0] and len(sys.argv) > 1:
    here = os.path.dirname(os.path.abspath(sys.argv[0]))
    from sage.repl.load import load as sage_load
    sage_load(os.path.join(here, "baseball_retrosheet.sage"), globals())
    season = int(sys.argv[1])
    teams = sys.argv[2:] if len(sys.argv) > 2 else None
    status = run_season(season, teams)
    sys.exit(int(0 if all(v == "ok" for v in status.values()) else 1))   ## int(): see above
