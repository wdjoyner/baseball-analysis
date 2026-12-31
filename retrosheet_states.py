"""Pure Python port of the Retrosheet state engine on main.

Copyright David Joyner, 2024. Modified BSD license: see README.md.
The parser is preserved from baseball_retrosheet.sage; the historical
Sage graph, plotting and report APIs are not included in this module.
"""
import os
import re

retrosheet_directory = os.path.join(os.path.expanduser(os.environ.get("RETROSHEET_DIR", ".")), "")
home_team_bats_first = False

def baseball_states():
    """
    Returns the (lexicographically sorted) list of 24 states.

    EXAMPLES:
        >>> L = baseball_states()
        >>> len(L)
        24
        >>> L[0]
         (0, 0, 0, 0)
        >>> L[23]
         (2, 1, 1, 1)

    """
    BB_states = [(0,0,0,0),(1,0,0,0),(2,0,0,0),(0,1,0,0),(1,1,0,0),(2,1,0,0),(0,0,1,0),(1,0,1,0),(2,0,1,0),(0,0,0,1),(1,0,0,1),(2,0,0,1),(0,1,1,0),(1,1,1,0),(2,1,1,0),(0,1,0,1),(1,1,0,1),(2,1,0,1),(0,0,1,1),(1,0,1,1),(2,0,1,1),(0,1,1,1),(1,1,1,1),(2,1,1,1)]
    return BB_states
    

def _fielding_credit(s, i):
    """
    Reads a fielding credit such as "63", "E6" or "5E4" in the string s,
    starting at position i.

    Returns (credit, safe, j), where credit is the substring read,
    safe is True if the credit contains an error (so the runner or batter
    is safe), and j is the position just after the credit.

    EXAMPLES:
        >>> _fielding_credit("64(1)3", 0)
         ('64', False, 2)
        >>> _fielding_credit("5E4)", 0)
         ('5E4', True, 3)
        >>> _fielding_credit("E2/TH", 0)
         ('E2', True, 2)

    """
    j = i
    if j < len(s) and s[j] == "E":
        return s[j:j+2], True, j+2
    while j < len(s) and s[j].isdigit():
        j = j + 1
    if j < len(s) and s[j] == "E":
        return s[i:j+2], True, j+2
    return s[i:j], False, j

def _paren_groups(s):
    """
    Returns the list of top-level parenthesized groups at the start of s
    (without the parentheses), and the rest of s.

    EXAMPLES:
        >>> _paren_groups("(E1/TH)(NR)(UR);B-1")
         (['E1/TH', 'NR', 'UR'], ';B-1')

    """
    groups = []
    while s.startswith("("):
        depth = 0
        for k in range(len(s)):
            if s[k] == "(":
                depth = depth + 1
            elif s[k] == ")":
                depth = depth - 1
                if depth == 0:
                    break
        groups.append(s[1:k])
        s = s[k+1:]
    return groups, s

def _split_outside_parens(s, sep):
    """
    Splits the string s at each character sep that is not inside parentheses.

    EXAMPLES:
        >>> _split_outside_parens("2-H(E1/TH)(NR);1-2", ";")
         ['2-H(E1/TH)(NR)', '1-2']
        >>> _split_outside_parens("FC1/BG1S-.2-H(E1/TH)(NR)", ".")
         ['FC1/BG1S-', '2-H(E1/TH)(NR)']

    """
    parts = []
    depth = 0
    cur = ""
    for c in s:
        if c == "(":
            depth = depth + 1
        elif c == ")":
            depth = depth - 1
        if c == sep and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur = cur + c
    parts.append(cur)
    return parts

def _runner_event(s, adv, play):
    """
    Processes a runner event (SB, CS, PO, POCS, POSB, possibly several
    separated by ";") at the start of s, updating adv and play in place.
    Returns the unread rest of s.
    """
    while True:
        m = re.match(r"(POCS|POSB|PO|CS|SB)([1-4])", s)
        if m is None:
            return s
        kind = m.group(1)
        b = int(m.group(2))
        s = s[m.end():]
        groups, s = _paren_groups(s)
        if kind in ["SB", "POSB"]:
            adv[b-1] = b
            for g in groups:
                if g in ["UR", "TUR"]:
                    adv[b-1] = 4
        elif kind in ["CS", "POCS"]:
            r = b - 1                    # the runner was on base b-1
            for g in groups:
                if len(g) > 0 and (g[0].isdigit() or g[0] == "E"):
                    credit, safe, j = _fielding_credit(g, 0)
                    if safe:
                        adv[r] = b       # an error lets the runner reach base b
                    play[r] = credit
                elif g in ["UR", "TUR"] and adv[r] >= 4:
                    adv[r] = 4
        else:                            # PO: pickoff of the runner on base b
            for g in groups:
                if len(g) > 0 and (g[0].isdigit() or g[0] == "E"):
                    credit, safe, j = _fielding_credit(g, 0)
                    play[b] = credit
        if s.startswith(";"):
            s = s[1:]
        else:
            return s

def parse_retrosheet_event(event_text):
    """
    Parses the event field (the last field) of a Retrosheet play record.

    Returns a pair (dest, out) of lists of length 4, indexed by
    0 = batter, 1 = runner on 1st, 2 = runner on 2nd, 3 = runner on 3rd:
    * dest[i] is the base the runner ends on (1, 2, 3, or 4 = scored),
      or 0 if the event doesn't move him,
    * out[i] is True if that runner (or the batter) is put out.
    A runner with dest[i] = 0 who is not out stays where he was.

    EXAMPLES:
        >>> parse_retrosheet_event("S9/L9.1-3;BX2(954)")
         ([0, 3, 0, 0], [True, False, False, False])
        >>> parse_retrosheet_event("DI.2-3")
         ([0, 0, 3, 0], [False, False, False, False])
        >>> parse_retrosheet_event("K+WP.3-H(NR);1-2")
         ([0, 2, 0, 4], [True, False, False, False])
        >>> parse_retrosheet_event("K+PB.1-2;B-1")
         ([1, 2, 0, 0], [False, False, False, False])
        >>> parse_retrosheet_event("64(1)3/GDP")
         ([0, 0, 0, 0], [True, True, False, False])
        >>> parse_retrosheet_event("5(2)4(1)/GDP/G5.B-1")
         ([1, 0, 0, 0], [False, True, True, False])
        >>> parse_retrosheet_event("CS3(25).1-2")
         ([0, 2, 0, 0], [False, False, True, False])
        >>> parse_retrosheet_event("E1/G23-.3-H;2-H(E1/TH)(NR)(UR);1-H(NR)(UR);B-3")
         ([3, 4, 4, 4], [False, False, False, False])

    """
    adv = [0, 0, 0, 0]
    play = ["", "", "", ""]
    kind = ""
    for c in "!#?":                                    ## scorer's annotations (exceptional play, etc.)
        event_text = event_text.replace(c, "")
    main_adv = _split_outside_parens(event_text.strip(), ".")
    main = main_adv[0]
    advances = ".".join(main_adv[1:])
    head = _split_outside_parens(main, "/")[0]
    head = head.replace("SBH", "SB4").replace("CSH", "CS4")
    m = re.match(r"[A-Z]*", head)
    token = m.group(0)
    rest = head[m.end():]
    if token == "":                                    ## fielded out, e.g. 63, 64(1)3, 8(B)84(2)
        kind = "OUT"
        adv[0] = 1
        i = 0
        while i < len(rest) and rest[i].isdigit():
            credit, safe, i = _fielding_credit(rest, i)
            if i < len(rest) and rest[i] == "(":
                base_char = rest[i+1]
                base = 0 if base_char == "B" else int(base_char)
                i = i + 3
                adv[base] = base + 1 if safe else 0
                play[base] = credit
            else:
                play[0] = credit
                adv[0] = 1 if safe else 0
                break
    elif token in ["S", "D", "T", "H", "HR", "DGR"]:   ## base hits
        kind = token
    elif token in ["E", "FC", "HP", "C", "I", "IW", "W"]:
        kind = token
        adv[0] = 1
    elif token == "K":
        kind = "K"
        if len(rest) > 0 and rest[0].isdigit():
            credit, safe, j = _fielding_credit(rest, 0)
            adv[0] = 1 if safe else 0
            play[0] = credit
            rest = rest[j:]
        else:
            play[0] = "2"
    elif token in ["SB", "CS", "PO", "POCS", "POSB"]:
        kind = token
        _runner_event(token + rest, adv, play)
    else:                                              ## WP, PB, BK, DI, OA, FLE, ...
        kind = token
    if kind in ["K", "W", "IW", "I", "HP"] and "+" in rest:
        extra = rest[rest.index("+")+1:]
        _runner_event(extra.replace("SBH", "SB4").replace("CSH", "CS4"), adv, play)
    ## the advances, e.g. 3-H(NR);2X3(65);B-1
    if advances != "":
        for a in _split_outside_parens(advances, ";"):
            m = re.match(r"([B123])([-X])([123H])", a)
            if m is None:
                continue
            base_from = 0 if m.group(1) == "B" else int(m.group(1))
            safe = (m.group(2) == "-")
            base_to = 4 if m.group(3) == "H" else int(m.group(3))
            groups, tail = _paren_groups(a[m.end():])
            if safe:
                adv[base_from] = base_to
            else:
                adv[base_from] = 0
            for g in groups:
                # Retrosheet's fall 2026 grammar allows caught-stealing
                # credits inside an advance, e.g. 1X3(CS3(15)).
                # Unwrap only the nested credit, not the runner identity:
                # the explicit advance's source (1 here) is authoritative.
                # SB3 is just a scoring modifier on a successful advance.
                caught = re.fullmatch(r"CS[23H4]\((.+)\)", g)
                if caught:
                    g = caught.group(1)
                if len(g) > 0 and (g[0].isdigit() or g[0] == "E"):
                    credit, has_error, j = _fielding_credit(g, 0)
                    if has_error and not safe:
                        safe = True                   ## an error cancels the out
                        adv[base_from] = base_to
                    elif base_from == 0 and kind == "K" and not has_error:
                        adv[0] = 0
                    if g[0] != "E":
                        play[base_from] = credit
                elif g in ["UR", "TUR"]:
                    adv[base_from] = 4 if base_to == 4 else adv[base_from]
                    if base_to == 4:
                        safe = True
                safe = (adv[base_from] != 0)
    ## defaults and clean-up, as in Chadwick's cw_parse_sanity_check
    hit_bases = {"S": 1, "D": 2, "DGR": 2, "T": 3, "H": 4, "HR": 4}
    if kind in hit_bases and adv[0] == 0 and play[0] == "":
        adv[0] = hit_bases[kind]
    if kind == "K" and play[0] == "2" and adv[0] > 0:
        play[0] = ""                                   ## e.g. K+WP.B-1: batter reached
    out = [play[b] != "" and not("E" in play[b]) for b in range(4)]
    for b in range(4):
        if out[b]:
            adv[b] = 0
    return adv, out

def apply_retrosheet_event(bases, event_text):
    """
    Applies a Retrosheet event to the base runners.

    Input: bases = (r1, r2, r3), each 0 or 1, and the event text.
    Returns (new_bases, outs_on_play, runs_on_play).

    EXAMPLES:
        >>> apply_retrosheet_event((0,1,0), "DI.2-3")
         ((0, 0, 1), 0, 0)
        >>> apply_retrosheet_event((1,0,0), "S9/L9.1-3;BX2(954)")
         ((0, 0, 1), 1, 0)
        >>> apply_retrosheet_event((1,0,1), "HR/F78.3-H;1-H")
         ((0, 0, 0), 0, 3)

    Runners that the event doesn't mention stay where they are (Retrosheet
    files list every runner who moves):

        >>> apply_retrosheet_event((1,0,1), "HR/F78")
         ((1, 0, 1), 0, 1)

    """
    adv, out = parse_retrosheet_event(event_text)
    occupied = [1] + list(bases)
    new = [0, 0, 0, 0]
    runs = 0
    outs = sum(1 for b in range(4) if out[b])
    for b in [3, 2, 1, 0]:
        if adv[b] >= 4 and not out[b]:
            runs = runs + 1
    for b in [3, 2, 1, 0]:
        if not occupied[b] or out[b] or adv[b] >= 4:
            continue
        if adv[b] == 0:
            if b > 0:
                new[b] = 1                             ## runner stays put
        else:
            new[adv[b]] = 1
    return (new[1], new[2], new[3]), outs, runs

def convert_to_state(current_game_state, play_record, season = 2023, verbose=False):
    """
    This function takes a play record (or a radj record), from the year season,
    and the current game state, and returns the modified game state.

    A "game state" is a 8-tuple (s0,s1,s2,s3,j,vs,hs,team_at_bat), where
    * s0 denotes the number of outs (represented as one of the integers 0,1,2)
    * s1 is 0 if there is no runner on 1st base and 1 otherwise,
    * s2 is 0 if there is no runner on 2nd base and 1 otherwise,
    * s3 is 0 if there is no runner on 3rd base and 1 otherwise,
    * j is the inning number,
    * vs is the current score of the visiting team,
    * hs is the current score of the home team,
    * team_at_bat = 0 if the visiting team is at bat, and = 1 if it's the home team.

    When the play makes the third out, the state returned is the state at the
    start of the next half-inning (see reset_state). A runner placed on base at
    the start of an extra inning (from 2020 on) is recorded in Retrosheet files
    by a radj record, e.g. "radj,haysa001,2", which this function also accepts.

    The parameter season is kept for compatibility; it is no longer needed.

    EXAMPLE:
        >>> current_game_state = (0,1,0,0,1,0,0,0)
        >>> play_record = "play,1,0,judga001,22,FBBFS,K"
        >>> convert_to_state(current_game_state, play_record)
         (1, 1, 0, 0, 1, 0, 0, 0)
        >>> play_record = "play,3,1,duckd001,21,BCBX,S4/G4.1-H"
        >>> current_game_state = (0,1,0,0,1,0,0,1)
        >>> convert_to_state(current_game_state, play_record)
         (0, 1, 0, 0, 1, 0, 1, 1)
        >>> play_record = "play,3,0,duckd001,21,BCBX,S4/G4.3-H;2-3;1-2"
        >>> current_game_state = (0,1,1,1,1,0,0,0)
        >>> convert_to_state(current_game_state, play_record)
         (0, 1, 1, 1, 1, 1, 0, 0)
        >>> play_record = "play,3,0,duckd001,21,BCBX,D4/G4.3-H"
        >>> current_game_state = (0,0,0,1,1,0,0,0)
        >>> convert_to_state(current_game_state, play_record)
         (0, 0, 1, 0, 1, 1, 0, 0)
        >>> play_record = "play,3,0,lemad001,21,BCBX,T9/L9D.2-H;1-H"
        >>> current_game_state = (0,1,1,0,1,0,0,0)
        >>> convert_to_state(current_game_state, play_record)
         (0, 0, 0, 1, 1, 2, 0, 0)
        >>> play_record = "play,1,0,lemad001,32,BBCBF.FB,W"
        >>> current_game_state = (0,0,0,0,1,0,0,0)
        >>> cgs = convert_to_state(current_game_state, play_record); cgs
         (0, 1, 0, 0, 1, 0, 0, 0)
        >>> play_record = "play,1,0,judga001,22,FBBFS,K"
        >>> cgs = convert_to_state(cgs, play_record); cgs
         (1, 1, 0, 0, 1, 0, 0, 0)
        >>> play_record = "play,1,0,rizza001,00,X,S9/L9+.1-2"
        >>> cgs = convert_to_state(cgs, play_record); cgs
         (1, 1, 1, 0, 1, 0, 0, 0)
        >>> play_record = "play,2,1,mounr001,01,FX,8/F8XD+"
        >>> cgs = (0,0,0,0,2,0,0,1)
        >>> cgs = convert_to_state(cgs, play_record); cgs
         (1, 0, 0, 0, 2, 0, 0, 1)
        >>> play_record = "play,2,1,hendg002,10,BX,S9/L9+"
        >>> cgs = convert_to_state(cgs, play_record); cgs
         (1, 1, 0, 0, 2, 0, 0, 1)
        >>> play_record = "play,2,1,uriar001,31,BBBCB,W.1-2"
        >>> cgs = convert_to_state(cgs, play_record); cgs
         (1, 1, 1, 0, 2, 0, 0, 1)
        >>> play_record = "play,2,1,fraza001,01,CX,S9/G34.2-H;1-3"
        >>> cgs = convert_to_state(cgs, play_record); cgs
         (1, 1, 0, 1, 2, 0, 1, 1)
        >>> play_record = "play,9,0,volpa001,00,.,NP"    # No Play: the state doesn't change
        >>> cgs = convert_to_state(cgs, play_record); cgs
         (1, 1, 0, 1, 2, 0, 1, 1)
        >>> cgs = (1, 1, 0, 0, 6, 0, 0, 0)
        >>> pr = "play,3,0,rizza001,32,BBCC1B.>S,K+CS2(26)/DP"
        >>> cgs = convert_to_state(cgs, pr); cgs
         (0, 0, 0, 0, 6, 0, 0, 1)
        >>> cgs = convert_to_state(cgs, "radj,haysa001,2"); cgs
         (0, 0, 1, 0, 6, 0, 0, 1)

    """
    if current_game_state is None:
        print(current_game_state, play_record, "\n Please enter a non-trivial game state.")
        return (0,0,0,0,0,0,0,0)
    gm_st = tuple(current_game_state)
    play_record = play_record.rstrip()
    spl_rec = play_record.split(",")
    if verbose and spl_rec[0] == "play":
        print("Batter is: ", spl_rec[3])
    if not(spl_rec[0]=="play") and not(spl_rec[0]=="radj"):
        print("This is only for play records. Try again with a retrosheet play record.")
        return gm_st
    (outs, r1, r2, r3, inning, vs, hs, team_at_bat) = gm_st
    if spl_rec[0]=="play" and spl_rec[-1] == "NP":    ## No Play: the state doesn't change
        if verbose:
            print("No Play")
        return gm_st
    if spl_rec[0]=="radj":                       ## runner placed on base, e.g. radj,haysa001,2
        base = int(spl_rec[2])
        bases = [r1, r2, r3]
        bases[base-1] = 1
        return (outs, bases[0], bases[1], bases[2], inning, vs, hs, team_at_bat)
    if (gm_st[0]>0) and (not(spl_rec[2]==str(gm_st[7]))):
        print(spl_rec, gm_st)
        print("The at-bat records between the state and the play record are inconsistent. Try again.")
        return gm_st
    field6 = spl_rec[-1]
    (b1, b2, b3), outs_on_play, runs = apply_retrosheet_event((r1, r2, r3), field6)
    outs = outs + outs_on_play
    if team_at_bat == 0:
        vs = vs + runs
    else:
        hs = hs + runs
    v = (outs, b1, b2, b3, inning, vs, hs, team_at_bat)
    return reset_state(v, season)

## The older, case-by-case versions of these functions are on the "baseball"
## branch. They are kept here as names for compatibility.


def reset_state(cgs, season = 2022):
    """
    Returns the reset game state when there are three outs: no outs, bases
    empty, and the other team at bat (the inning goes up by one after the
    home team bats).

    A runner placed on 2nd base at the start of an extra inning (2020 on) is
    not added here: Retrosheet files record it with a radj record, which
    convert_to_state processes. This also handles 7-inning games and the
    postseason (which has no such runner) correctly.
    The parameter season is kept for compatibility; it is no longer needed.

    In the rare games where the home team bats first (Retrosheet's
    "info,htbf,true", e.g. some relocated games in 2020), the global
    home_team_bats_first is True; event_file_to_game_states sets it
    for each game.

    EXAMPLES:
        >>> cgs = (3, 0, 1, 0, 5, 3, 3, 1)
        >>> cgs = reset_state(cgs); cgs
         (0, 0, 0, 0, 6, 3, 3, 0)
        >>> season = 2018
        >>> cgs = (3, 0, 1, 0, 11, 3, 3, 1)
        >>> cgs = reset_state(cgs, season); cgs
         (0, 0, 0, 0, 12, 3, 3, 0)

    """
    (outs, r1, r2, r3, inning, vs, hs, team_at_bat) = cgs
    if outs < 3:
        return tuple(cgs)
    second_half = 0 if home_team_bats_first else 1
    if team_at_bat == second_half:
        return (0, 0, 0, 0, inning + 1, vs, hs, 1 - team_at_bat)
    return (0, 0, 0, 0, inning, vs, hs, 1 - team_at_bat)

def event_file_to_game_states(game_file, verbose=False):
    """
    This returns the list of plays (and radj records) and the corresponding
    game states (the state after each play). No Play (NP) records are skipped.

    The game_file is a path relative to retrosheet_directory (or an absolute path).

    This function is useful for debugging output flagged by the
    warning "The at-bat records between the state and the play record are inconsistent. Try again."

    verbose=True returns results from inning_ender as well

    EXAMPLES:
        >>> game_file = "BAL-home_2023/NYA-BAL-2023-04-08-0.txt"
        >>> L = event_file_to_game_states(game_file)
        >>> L[0]
         ('play,1,0,lemad001,22,BCFBS,K', (1, 0, 0, 0, 1, 0, 0, 0))

    """
    if verbose:
        raise NotImplementedError('Legacy inning_ender reporting is not ported')
    import os
    global home_team_bats_first
    if os.path.isabs(game_file):
        game_file0 = game_file
    else:
        game_file0 = retrosheet_directory + game_file
    f = open(game_file0)
    lines = f.readlines()
    f.close()
    ans = []
    cgs = (0,0,0,0,1,0,0,0)
    season = 2023                            #### default initialization
    for f1 in lines:
        f2 = f1.rstrip()
        spl_rec = f2.split(",")
        if spl_rec[0]=="id":
            season = int(spl_rec[1][3:7])    #### corrected season
            cgs = (0,0,0,0,1,0,0,0)
            home_team_bats_first = False
        if spl_rec[0]=="info" and spl_rec[1]=="htbf" and spl_rec[2]=="true":
            home_team_bats_first = True
            cgs = (0,0,0,0,1,0,0,1)
        is_play = (spl_rec[0]=="play" and len(spl_rec)>6 and spl_rec[6]!="NP")
        if is_play or spl_rec[0]=="radj":
            cgs = convert_to_state(cgs, f2, season)
            if not(verbose):
                ans = ans + [(f2, cgs)]
            else:
                ans = ans + [(f2, cgs, inning_ender(f2, game_file)[-1])]
    return ans


##################################################################################
## using event_file_to_game_states is isn't too hard to write a Boolean function
## which answers the question:
## did the at-bat team score a run sometime later that same inning?
## Input: * a play (as a string), and
##        * an event file (or game file)
## Output: True/False
##################################################################################
