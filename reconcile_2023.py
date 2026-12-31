#!/usr/bin/env python3
"""Reconcile the printed error ledger with current validated 2023 events.

Copyright David Joyner, 2026. Modified BSD license, see README.
Matching is conservative: unique date/opponent/inning/side/event keys only.
Unmatched records are evidence of a difference, not proof of data revision.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import subprocess

from export_errors import POSITIONS, STATES, write_csv
from reproduce_2023 import extract_published, reconstruct, compare, rows, base_group

GAME = re.compile(r"(?m)^[ \t]*game[ \t]+([A-Z]{3}) vs ([A-Z]{3}) on (\d{8})(?:[ \t]+\(([12])/2\))?[ \t]*$")
PLAY = re.compile(r"(?m)^[ \t]*(?:\d+\.[ \t]*)?error[ \t]+play,(\d+),([01]),([^,\n]+),([^,\n]*),([^,\n]*),(\S+)")
STATE = r"\(\s*(\d+(?:\s*,\s*\d+){7})\s*\)"
FIELDER = re.compile(r"(?m)^[ \t]*fielder[ \t]+([1-9](?:[ \t]*,[ \t]*[1-9])*[ \t]*,?)[ \t]+\([^\n]*?\b(home|visiting) team\)")
SIDE = {"0": "home", "1": "visitor"}


def normal(event):
    # Retrosheet's non-semantic scorer annotations; retain all fielding
    # credits, modifiers, and advances. Do not fuzzy-match changed events.
    return re.sub(r"[!#?]", "", event)


def ledger(text):
    """Parse each printed game/error/state/position block; report omissions."""
    chapters = re.split(r"(?m)^[ \t\f]*Chapter[ \t]+(\d+)[ \t]*$", text)
    entries, warnings = [], []
    for j in range(1, len(chapters), 2):
        ch = int(chapters[j])
        if not 4 <= ch <= 33:
            continue
        body = chapters[j+1]
        team = re.search(r"(?m)^\s*[^\n]+\(([A-Z]{3})\)\s*$", body).group(1)
        sections = re.split(rf"(?im)^\s*{ch}\.2\s+Game-by-game totals\s*$",
                            body, maxsplit=1)
        if len(sections) != 2:
            warnings.append(f"{team}: no game-by-game section")
            continue
        section = sections[1]
        games = list(GAME.finditer(section))
        for i, g in enumerate(games):
            b = section[g.end():games[i+1].start() if i+1 < len(games) else len(section)]
            away, home, date, game_number = g.groups()
            p = PLAY.search(b)
            before = re.search(r"state before\s+"+STATE,b)
            after = re.search(r"state after\s+"+STATE,b)
            field = FIELDER.search(b)
            if not (p and before and after and field) or team != home:
                warnings.append(f"{team} {date} {i+1}: incomplete printed block")
                continue
            inning, batting, batter, count, pitches, event = p.groups()
            pre = tuple(map(int,before.group(1).split(",")))
            post = tuple(map(int,after.group(1).split(",")))
            positions, label = field.groups()
            positions = [POSITIONS[int(p)] for p in re.findall(r"[1-9]",positions)]
            if field.group(1).strip().endswith(","):
                warnings.append(f"{team} {date} {i+1}: incomplete printed fielder list")
            side = "visitor" if label == "visiting" else "home"
            run_index = 6 if batting == "1" else 5
            entries.append(dict(chapter=ch, home=home, away=away,date=date,
                inning=int(inning), side=side, batting_side=SIDE[batting],
                batter=batter,event=event,position=positions[0],positions=positions,
                game_number=game_number,
                state=pre[:4],pre=pre,post=post,
                runs=post[run_index]-pre[run_index],
                ordinal=i+1))
        count = len(list(PLAY.finditer(section)))
        if count != len(games):
            warnings.append(f"{team}: {count} error lines vs {len(games)} game headings")
    return entries,warnings


def old_key(r):
    return (r["home"],r["away"],r["date"],r["inning"],
            r["batting_side"],normal(r["event"]))


def new_key(r):
    return (r["home_team"],r["away_team"],r["game_id"][3:11],
            int(r["inning"]),r["fielding_side"],normal(r["event"]))


def match_events(old,new):
    a,b = defaultdict(list),defaultdict(list)
    for r in old:
        a[old_key(r)].append(r)
    for r in new:
        b[new_key(r)].append(r)
    pairs,only_old,only_new,ambiguous = [],[],[],[]
    for k in sorted(a.keys() | b.keys()):
        x,y = a[k],b[k]
        # Resolve explicit doubleheader game numbers before considering the
        # coarser key. Never match an explicit number to a different game.
        for number in ("1","2"):
            ox=[r for r in x if r.get("game_number")==number]
            ny=[r for r in y if r["game_id"][-1]==number]
            if len(ox)==len(ny)==1:
                pairs.append((ox[0],ny[0]))
                x.remove(ox[0])
                y.remove(ny[0])
        if len(x)==len(y)==1 and (x[0].get("game_number") is None or
                                  x[0]["game_number"]==y[0]["game_id"][-1]):
            pairs.append((x[0],y[0]))
        elif not y:
            only_old.extend(x)
        elif not x:
            only_new.extend(y)
        else:
            ambiguous.append((k,x,y))
    return pairs,only_old,only_new,ambiguous


def old_contrib(r):
    k = (r["home"],r["side"])
    c = Counter({k+("error_count",""):1,k+("runs",""):r["runs"]})
    for position in r["positions"]:
        c[k+("position",position)] += 1
    s = r["state"]
    if s in STATES:
        c[k+("base_group",base_group(s))] += 1
        c[k+("state",",".join(map(str,s)))] += 1
    return c


def new_contrib(r):
    k = (r["home_team"],r["fielding_side"])
    s = tuple(int(r[f]) for f in ("outs","on_first","on_second","on_third"))
    c = Counter({k+("error_count",""):1,k+("runs",""):int(r["runs_on_play"]),
                 k+("base_group",base_group(s)):1,
                 k+("state",",".join(map(str,s))):1})
    for p in r["positions"].split(";"):
        c[k+("position",p)] += 1
    return c


def accumulate(records,contrib):
    # Counter.update, unlike Counter addition, retains negative score deltas.
    c = Counter()
    for r in records:
        c.update(contrib(r))
    return c


def reconcile(text,directory,output):
    cells,issues = extract_published(text)
    old,ledger_issues = ledger(text)
    new = rows(directory/"error_plays.csv")
    pairs,only_old,only_new,ambiguous = match_events(old,new)
    team,state,group,pos,_ = reconstruct(directory)
    published = compare(cells,team,state,group,pos)
    all_o = accumulate(old,old_contrib)
    all_n = accumulate(new,new_contrib)
    paired_o = accumulate((a for a,b in pairs),old_contrib)
    paired_n = accumulate((b for a,b in pairs),new_contrib)
    out = []
    for ch,club,side,metric,cat,printed,current,alt,delta,status in published:
        k = club,side,metric,cat
        assert all_n[k]==current, (k,all_n[k],current)
        # Exact telescoping decomposition, even when several causes coexist.
        table_gap = all_o[k]-printed
        matched_change = paired_n[k]-paired_o[k]
        unmatched_change = (all_n[k]-paired_n[k])-(all_o[k]-paired_o[k])
        assert delta == table_gap+matched_change+unmatched_change
        tags = []
        if table_gap:
            tags.append("printed_table_vs_ledger")
        if matched_change:
            tags.append("matched_event_credit_state_or_score")
        if unmatched_change:
            tags.append("unmatched_or_ambiguous_events")
        out.append([ch,club,side,metric,cat,printed,current,alt,delta,
                    all_o[k],table_gap,matched_change,unmatched_change,
                    ";".join(tags) or "no_net_difference"])
    output.mkdir(parents=True,exist_ok=False)
    write_csv(output/"cell_reconciliation.csv",
        ["chapter","home_team","fielding_side","metric","category","published",
         "recomputed","alternative","difference","printed_ledger_reconstruction",
         "ledger_minus_printed","matched_event_change","unmatched_event_change",
         "evidence_categories"],out)
    pair_rows = []
    for a,b in pairs:
        modern_state = tuple(int(b[f]) for f in ("outs","on_first","on_second","on_third"))
        actual_pos = b["positions"].split(";")
        pair_rows.append([b["game_id"],b["event_id"],a["chapter"],a["ordinal"],a["batter"],
            a["event"],a["side"],b["fielding_side"],";".join(a["positions"]),b["positions"],
            ",".join(map(str,a["state"])),",".join(map(str,modern_state)),
            a["runs"],int(b["runs_on_play"]),int(b["runs_on_play"])-a["runs"],
            int(a["side"]!=b["fielding_side"]),int(a["state"]!=modern_state),
            int(bool(Counter(a["positions"])-Counter(actual_pos))),int(len(actual_pos)>1)])
    write_csv(output/"matched_events.csv",
        ["game_id","event_id","chapter","printed_block","batter","event",
         "printed_side","current_side","printed_position","current_positions",
         "printed_state","current_state","printed_runs","current_runs","run_difference",
         "side_differs","state_differs","position_absent","multiple_current_errors"],pair_rows)
    write_csv(output/"unmatched_printed.csv",
        ["chapter","home","away","date","inning","side","event","runs","position"],
        ([r[k] for k in ("chapter","home","away","date","inning","side","event","runs","position")]
         for r in only_old))
    write_csv(output/"unmatched_current.csv",
        ["game_id","event_id","inning","fielding_side","event","runs_on_play","positions",
         "opening_event","extra_inning"],
        ([r[k] for k in ("game_id","event_id","inning","fielding_side","event","runs_on_play","positions")]
         +[int(r["event_id"]=="1"),int(int(r["inning"])>=10)] for r in only_new))
    write_csv(output/"ambiguous_keys.csv",
        ["home","away","date","inning","fielding_side","event","printed_count","current_count"],
        ([*k,len(a),len(b)] for k,a,b in ambiguous))
    differences = [r for r in out if r[8]]
    categories = Counter(r[13] for r in differences)
    info = dict(printed_ledger_rows=len(old),current_error_plays=len(new),
        unique_matches=len(pairs),printed_only=len(only_old),current_only=len(only_new),
        ambiguous_keys=len(ambiguous),ambiguous_printed=sum(len(a) for _,a,b in ambiguous),
        ambiguous_current=sum(len(b) for _,a,b in ambiguous),
        matched_run_differences=sum(r[14]!=0 for r in pair_rows),
        matched_run_delta=sum(r[14] for r in pair_rows),
        matched_state_differences=sum(r[16] for r in pair_rows),
        matched_side_differences=sum(r[15] for r in pair_rows),
        matched_position_absent=sum(r[17] for r in pair_rows),
        matched_multiple_errors=sum(r[18] for r in pair_rows),
        matched_extra_inning_side_differences=sum(
            a["side"]!=b["fielding_side"] and a["inning"]>=10 for a,b in pairs),
        unmatched_current_opening_events=sum(r["event_id"]=="1" for r in only_new),
        unmatched_current_extra_innings=sum(int(r["inning"])>=10 for r in only_new),
        printed_cells=len(out),different_cells=len(differences),
        difference_evidence=dict(categories),extraction_warnings=issues,
        ledger_warnings=ledger_issues,
        expected_absent_table="LAN position table, chapter 17",
        run_table_decomposition={name:sum(r[i] for r in out if r[3]=="runs")
                                 for name,i in (("total",8),("table_gap",10),
                                                ("matched_change",11),("unmatched_change",12))})
    (output/"reconciliation.json").write_text(json.dumps(info,indent=2)+"\n")
    print(json.dumps(info,indent=2))
    print("EXAMPLES: matched events with different score increments")
    for r in [row for row in pair_rows if row[14]][:8]:
        print(r[0],r[1],r[5],"printed",r[12],"current",r[13])
    return info


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("pdf",type=Path)
    p.add_argument("exports",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    text=subprocess.run(["pdftotext","-layout",str(a.pdf),"-"],check=True,
                        capture_output=True,text=True,encoding="utf-8").stdout
    reconcile(text,a.exports,a.output)
