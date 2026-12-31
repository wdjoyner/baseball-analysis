#!/usr/bin/env python3
"""M2b: season statistics with explicit populations and denominators.

Copyright David Joyner, 2026. Modified BSD license (see README).
Requires the M1 export and the matching Retrosheet event and game-log files.
"""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
from statistics import mean, pstdev
import tempfile

from export_errors import (chadwick, POSITIONS, STATES, MEASURES,
                           read_gamelog, sha256, write_csv)

# cwevent standard and extended fields, in their documented order.
FIELDS = "0,1,3,4,26,27,28,34,35,36,37,38,39,51,52,54,56,96"
EXTENDED = "0,2,45"
CORE = [*MEASURES, "scoring_error_plays", "runs", "scoring_plays",
        "pa", "ab", "hits", "hr", "bb", "so", "hbp", "roe", "sh", "sf", "interference"]
STATE_FIELDS = ["outs","on_first","on_second","on_third"]
KEY_FIELDS = ["scope","club","fielding_side"]
RATES = ["error_play_rate","errors_per_game","runs_per_error_play",
         "scoring_probability_on_error_play","scoring_probability_all_plays",
         "der_opportunities","der"]


def rows(path):
    with path.open(newline="",encoding="utf-8") as f:
        return list(csv.DictReader(f))


def flag(s):
    if s not in ("T","F"):
        raise ValueError(f"Unexpected Chadwick flag: {s!r}")
    return int(s == "T")


def decode(row):
    (gid,away,bat,outs,b1,b2,b3,code,pa,ab,hit,sh,sf,nerr,p1,p2,p3,
     event_id,home,fielding,runs)=row
    bat,outs,code,hit,nerr,runs=map(int,(bat,outs,code,hit,nerr,runs))
    if bat not in (0,1) or outs not in range(3) or nerr not in range(4):
        raise ValueError(f"Invalid event: {row}")
    if fielding != (away if bat else home) or home == away or gid[:3] != home:
        raise ValueError(f"Team attribution: {row}")
    if hit not in range(5) or runs not in range(5) or code not in range(2,24):
        raise ValueError(f"Invalid event code/count: {row}")
    credits=[POSITIONS[int(p or 0)] for p in (p1,p2,p3)[:nerr]]
    pa,ab,sh,sf=map(flag,(pa,ab,sh,sf))
    c=Counter(plays=1,error_plays=int(nerr>0),errors=nerr,
              runs_on_error_plays=runs if nerr else 0,
              scoring_error_plays=int(nerr>0 and runs>0),
              runs=runs,scoring_plays=int(runs>0),
              pa=pa,ab=ab,hits=int(hit>0),hr=int(hit==4),
              bb=int(code in (14,15)),so=int(code==3),hbp=int(code==16),
              roe=int(code==18),sh=sh,sf=sf,interference=int(code==17))
    if c["hits"] and not pa or c["roe"] and not pa:
        raise ValueError(f"Non-PA hit or ROE: {row}")
    return gid,int(event_id),home,away,fielding,("visitor" if bat else "home"),(
        outs,int(bool(b1)),int(bool(b2)),int(bool(b3))),c,credits


def ratio(n,d):
    return n/d if d else ""


def der_parts(c):
    # Formula in original book sec. 3.2. PA includes interference.
    # ROE means primary event code 18 (not every play with an error).
    d=c["pa"]-c["bb"]-c["so"]-c["hbp"]-c["hr"]
    failed=c["hits"]+c["roe"]-c["hr"]
    if not 0<=failed<=d:
        raise ValueError(f"Impossible DER components: {c}")
    return d,ratio(d-failed,d)


def rates(c,games):
    d,der=der_parts(c)
    return [ratio(c["error_plays"],c["plays"]),ratio(c["errors"],games),
            ratio(c["runs_on_error_plays"],c["error_plays"]),
            ratio(c["scoring_error_plays"],c["error_plays"]),
            ratio(c["scoring_plays"],c["plays"]),d,der]


def groups(home,fielding,side):
    # Home-club visitor means all opposing defenses at designated home
    # games; fielding-club visitor is the actual club's away defense.
    return [("home_club",home,side),("home_club",home,"all"),
            ("fielding_club",fielding,side),("fielding_club",fielding,"all"),
            ("league","MLB",side),("league","MLB","all")]


def accumulate(events):
    totals=defaultdict(Counter)
    states=defaultdict(Counter)
    positions=Counter()
    games=defaultdict(set)
    pergame=defaultdict(Counter)
    errors={}
    seen=set()
    for row in events:
        gid,eid,home,away,fielding,side,s,c,credits=decode(row)
        if (gid,eid) in seen:
            raise ValueError(f"Duplicate event: {gid} {eid}")
        seen.add((gid,eid))
        pergame[gid][side+"_errors"]+=c["errors"]
        batting_side="home" if side=="visitor" else "visitor"
        pergame[gid][batting_side+"_runs"]+=c["runs"]
        for m in ("pa","ab","hits","hr","bb","so","hbp","sh","sf","interference"):
            pergame[gid][batting_side+"_"+m]+=c[m]
        if credits:
            errors[gid,eid]=(home,away,fielding,side,s,c["runs"],Counter(credits))
        for k in groups(home,fielding,side):
            totals[k].update(c)
            states[k+s].update(c)
            games[k].add(gid)
            for p in credits:
                positions[k+(p,)]+=1
    return totals,states,positions,games,pergame,errors,seen


def validate(season, reference, gamelog, totals, states, positions, games,
             pergame, errors, seen):
    manifest=json.loads((reference/"manifest.json").read_text())
    if manifest["season"]!=season or manifest.get("gamelog_sha256")!=sha256(gamelog):
        raise ValueError("M1 manifest season or game-log hash mismatch")
    log=read_gamelog(gamelog)
    if set(log)!=set(pergame):
        raise ValueError("Game coverage mismatch")
    for gid,ref in log.items():
        got=tuple(pergame[gid][k] for k in ("visitor_runs","home_runs","visitor_errors","home_errors"))
        if got!=ref:
            raise ValueError(f"Game totals {gid}: {got} != {ref}")
    league=totals["league","MLB","all"]
    if (len(log),len(seen),len(errors),league["errors"])!=tuple(
            manifest[k] for k in ("games","plays","error_plays","errors")):
        raise ValueError("M1 season totals mismatch")
    for filename,metric,data,fields in [
        ("team_summary.csv","counts",totals,[]),
        ("state_summary.csv","counts",states,STATE_FIELDS),
        ("position_summary.csv","positions",positions,["position"]),
    ]:
        expected=set()
        for r in rows(reference/filename):
            k=("home_club",r["home_team"],r["fielding_side"])
            k+=tuple(int(r[f]) if f in STATE_FIELDS else r[f] for f in fields)
            if k in expected:
                raise ValueError(f"Duplicate reference row: {k}")
            expected.add(k)
            if metric=="counts":
                if any(data[k][m]!=int(r[m]) for m in MEASURES):
                    raise ValueError(f"M1 {filename} differs: {k}")
            elif data[k]!=int(r["errors"]):
                raise ValueError(f"M1 position differs: {k}")
        if len(expected)!={"team_summary.csv":60,"state_summary.csv":1440,
                           "position_summary.csv":600}[filename]:
            raise ValueError(f"Incomplete {filename}")
    old={}
    for r in rows(reference/"error_plays.csv"):
        key=r["game_id"],int(r["event_id"])
        if key in old:
            raise ValueError("Duplicate error event in M1 detail")
        old[key]=(r["home_team"],r["away_team"],r["fielding_team"],r["fielding_side"],
                  tuple(int(r[f]) for f in STATE_FIELDS),int(r["runs_on_play"]),
                  Counter(r["positions"].split(";")))
    if old!=errors:
        raise ValueError("M1 error event detail differs")
    # Club-season game counts and errors are checked against the game log
    # independently of the event grouping.
    expected_games=defaultdict(set)
    expected_errors=Counter()
    with gamelog.open(encoding="latin-1",newline="") as f:
        for r in csv.reader(f):
            if not r:
                continue
            gid=r[6]+r[0]+r[1]
            # Retrosheet game-log batting fields 22–37 (visitor) and
            # 50–65 (home), one-based. Walks include intentional walks.
            for batting_side,offset in (("visitor",0),("home",28)):
                indices={"ab":21,"hits":22,"hr":25,"sh":27,"sf":28,
                         "hbp":29,"bb":30,"so":32,"interference":36}
                ref={m:int(r[i+offset]) for m,i in indices.items()}
                ref["pa"]=sum(ref[m] for m in ("ab","bb","hbp","sh","sf","interference"))
                for m,v in ref.items():
                    if pergame[gid][batting_side+"_"+m]!=v:
                        raise ValueError(f"Game batting totals {gid} {batting_side} {m}: "
                                         f"{pergame[gid][batting_side+'_'+m]} != {v}")
            for club,side,count in [(r[3],"visitor",int(r[45])),
                                    (r[6],"home",int(r[73]))]:
                for k in groups(r[6],club,side):
                    expected_games[k].add(gid)
                    expected_errors[k]+=count
    if expected_games!=games or set(expected_games)!=set(totals):
        raise ValueError("Club game coverage mismatch")
    for k in totals:
        if totals[k]["errors"]!=expected_errors[k]:
            raise ValueError(f"Club error total mismatch: {k}")
        if any(sum(states[k+s][m] for s in STATES)!=totals[k][m] for m in CORE):
            raise ValueError(f"State totals mismatch: {k}")
        if sum(positions[k+(p,)] for p in POSITIONS)!=totals[k]["errors"]:
            raise ValueError(f"Position totals mismatch: {k}")
    for scope in ("home_club","fielding_club"):
        clubs={k[1] for k in totals if k[0]==scope}
        if len(clubs)!=30:
            raise ValueError(f"Expected 30 clubs in {scope}")
        for side in ("home","visitor","all"):
            for m in CORE:
                if sum(totals[scope,t,side][m] for t in clubs)!=totals["league","MLB",side][m]:
                    raise ValueError(f"League totals mismatch: {scope} {side} {m}")
    return manifest


def summarize(season,events,gamelog,reference,output):
    events,reference,gamelog,output=map(Path,(events,reference,gamelog,output))
    events=events.resolve()
    manifest=json.loads((reference/"manifest.json").read_text())
    for name,digest in manifest["input_sha256"].items():
        if sha256(events/name)!=digest:
            raise ValueError(f"M1 source hash mismatch: {name}")
    files=sorted([*events.glob(f"{season}*.EVA"),*events.glob(f"{season}*.EVN")])
    if len(files)!=30:
        raise ValueError("Expected 30 team files")
    args=["-y",str(season),"-f",FIELDS,"-x",EXTENDED,*[p.name for p in files]]
    totals,states,positions,games,pergame,errors,seen=accumulate(chadwick("cwevent",args,events))
    manifest=validate(season,reference,gamelog,totals,states,positions,games,
                      pergame,errors,seen)
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=".season-stats-") as tmp:
        dest=Path(tmp)/"result"
        dest.mkdir()
        write_csv(dest/"summary.csv",["season",*KEY_FIELDS,"games",*CORE,*RATES],
                  ([season,*k,len(games[k]),*[c[m] for m in CORE],*rates(c,len(games[k]))]
                   for k,c in sorted(totals.items())))
        write_csv(dest/"states.csv",["season",*KEY_FIELDS,*STATE_FIELDS,*CORE,
                    "share_of_plays","share_of_error_plays","error_probability_given_state"],
                  ([season,*k,*s,*[states[k+s][m] for m in CORE],
                    ratio(states[k+s]["plays"],c["plays"]),
                    ratio(states[k+s]["error_plays"],c["error_plays"]),
                    ratio(states[k+s]["error_plays"],states[k+s]["plays"])]
                   for k,c in sorted(totals.items()) for s in STATES))
        write_csv(dest/"positions.csv",["season",*KEY_FIELDS,"position","errors","share_of_errors"],
                  ([season,*k,p,positions[k+(p,)],ratio(positions[k+(p,)],c["errors"])]
                   for k,c in sorted(totals.items()) for p in POSITIONS))
        clubs={k[1]:c for k,c in totals.items() if k[0]=="fielding_club" and k[2]=="all"}
        rankings=[]
        league_stats=[]
        for metric,values,descending in [
            ("errors",{t:c["errors"] for t,c in clubs.items()},False),
            ("error_play_rate",{t:ratio(c["error_plays"],c["plays"]) for t,c in clubs.items()},False),
            ("der",{t:der_parts(c)[1] for t,c in clubs.items()},True)]:
            mu,sd=mean(values.values()),pstdev(values.values())
            league_stats.append([season,metric,len(values),mu,sd,min(values.values()),max(values.values())])
            for club,value in sorted(values.items(),key=lambda kv:(-kv[1] if descending else kv[1],kv[0])):
                rank=1+sum(v>value if descending else v<value for v in values.values())
                rankings.append([season,metric,club,value,rank,ratio((value-mu)*(1 if descending else -1),sd)])
        write_csv(dest/"rankings.csv",["season","metric","club","value","rank","good_direction_z"],rankings)
        write_csv(dest/"league_statistics.csv",["season","metric","clubs","mean","population_sd","min","max"],league_stats)
        lc=totals["league","MLB","all"]
        info=dict(season=season,validation="M1 detail and aggregate parity; game runs, errors, batting totals and actual club errors against game log",
                  games=manifest["games"],plays=lc["plays"],error_plays=lc["error_plays"],
                  errors=lc["errors"],runs_on_error_plays=lc["runs_on_error_plays"],
                  scoring_error_plays=lc["scoring_error_plays"],der=der_parts(lc)[1],
                  reference_manifest_sha256=sha256(reference/"manifest.json"),
                  gamelog_sha256=sha256(gamelog),
                  output_sha256={p.name:sha256(p) for p in sorted(dest.glob("*.csv"))})
        (dest/"manifest.json").write_text(json.dumps(info,indent=2)+"\n")
        dest.rename(output)
    print(json.dumps(info,indent=2))
    return info


def combine(output,inputs):
    output=Path(output)
    manifests=[]
    for p in map(Path,inputs):
        m=json.loads((p/"manifest.json").read_text())
        for file,digest in m["output_sha256"].items():
            if sha256(p/file)!=digest:
                raise ValueError(f"Output hash mismatch: {p/file}")
        manifests.append((m,p))
    if not manifests or len({m["season"] for m,_ in manifests})!=len(manifests):
        raise ValueError("Require distinct seasons")
    if output.exists():
        raise FileExistsError(output)
    output.mkdir(parents=True)
    for name in sorted(manifests[0][0]["output_sha256"]):
        header=None
        with (output/name).open("w",newline="",encoding="utf-8") as out:
            writer=csv.writer(out)
            for m,p in sorted(manifests,key=lambda x:x[0]["season"]):
                with (p/name).open(newline="",encoding="utf-8") as f:
                    reader=csv.reader(f)
                    h=next(reader)
                    if header is None:
                        header=h
                        writer.writerow(h)
                    if h!=header:
                        raise ValueError(f"Schema mismatch: {p/name}")
                    for r in reader:
                        if int(r[0])!=m["season"]:
                            raise ValueError(f"Wrong season: {p/name}")
                        writer.writerow(r)
    (output/"manifest.json").write_text(json.dumps(
        {"seasons":[m for m,_ in sorted(manifests,key=lambda x:x[0]["season"])],
         "output_sha256":{p.name:sha256(p) for p in sorted(output.glob("*.csv"))}},indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("season")
    a.add_argument("year",type=int)
    for x in ("events","gamelog","reference","output"):
        a.add_argument(x,type=Path)
    b=sub.add_parser("combine")
    b.add_argument("output",type=Path)
    b.add_argument("inputs",nargs="+",type=Path)
    args=p.parse_args()
    if args.cmd=="season":
        summarize(args.year,args.events,args.gamelog,args.reference,args.output)
    else:
        combine(args.output,args.inputs)
