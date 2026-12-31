#!/usr/bin/env python3
"""M4b: event composition, dependence sensitivity and realized RE24."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime
import csv
import json
import math
from pathlib import Path

from export_errors import chadwick, read_gamelog, sha256, write_csv, POSITIONS
from season_stats import rows

FIELDS="0,1,2,3,4,26,27,28,34,35,37,38,40,47,48,51,52,54,56,96"
EXTENDED="0,2,14,45,55"
TYPES=("ground","air","contact_unknown","strikeout","other_batter","runner_only")
STATES=range(24)
TERMINAL=24
# State index = 8*outs + occupancy bit mask.
def decode(row):
    (gid,away,inn,bat,o,b1,b2,b3,code,pa,hit,sh,outs,ball,bunt,nerr,
     p1,p2,p3,eid,home,fielding,end,runs,later)=row
    inn,bat,o,code,hit,outs,nerr,eid,end,runs,later=map(int,
        (inn,bat,o,code,hit,outs,nerr,eid,end,runs,later))
    if bat not in (0,1) or not 0<=o<3 or not 0<=end<8 or not 0<=o+outs<=3:
        raise ValueError(f"Invalid state: {row}")
    if pa not in ("T","F") or sh not in ("T","F") or bunt not in ("T","F"):
        raise ValueError(f"Invalid flag: {row}")
    if fielding!=(away if bat else home) or gid[:3]!=home or away==home:
        raise ValueError("Wrong team attribution")
    if not 0<=nerr<=3 or not 0<=runs<=4 or later<0:
        raise ValueError("Invalid count")
    s=8*o+bool(b1)+2*bool(b2)+4*bool(b3)
    t=TERMINAL if o+outs==3 else 8*(o+outs)+end
    contact=pa=="T" and code in (2,18,19,20,21,22,23)
    kind=("ground" if ball=="G" else "air" if ball in ("F","L","P") else "contact_unknown") if contact else (
        "strikeout" if code==3 and pa=="T" else "other_batter" if pa=="T" else "runner_only")
    # Modern out-type analogue: excludes all primary FC and sacrifice
    # hits; official primary ROE, not Ruane's expanded definition.
    analogue=kind if code in (2,3,18) and pa=="T" and sh=="F" else ""
    credits=Counter(POSITIONS[int(p or 0)] for p in (p1,p2,p3)[:nerr])
    return (gid,eid,inn,bat,s,t,runs,later,nerr,kind,pa=="T",contact,analogue,code==18,home,away,credits)


def validate_half(plays):
    """Check within-half transitions and suffix sums; identify complete halves."""
    complete=plays[-1][5]==TERMINAL
    future=0
    for p in reversed(plays):
        if p[7]!=future:
            raise ValueError(f"Later-run mismatch: {p[:9]}, expected {future}")
        future+=p[6]
    for a,b in zip(plays,plays[1:]):
        if a[5]!=b[4]:
            raise ValueError(f"Within-half state mismatch: {a[:9]} {b[:9]}")
    if plays[0][2]<=9 and plays[0][4]!=0:
        raise ValueError(f"Nonempty regulation start: {plays[0][:9]}")
    return complete


def extract(year,events,log,reference,stats,output):
    events,log,reference,stats,output=map(Path,(events,log,reference,stats,output))
    events=events.resolve()
    m=json.loads((reference/"manifest.json").read_text())
    sm=json.loads((stats/"manifest.json").read_text())
    if m["season"]!=year or sm["season"]!=year or m["gamelog_sha256"]!=sha256(log) or sm["reference_manifest_sha256"]!=sha256(reference/"manifest.json"):
        raise ValueError("Input provenance mismatch")
    for name,digest in m["input_sha256"].items():
        if sha256(events/name)!=digest:
            raise ValueError("Input hash mismatch")
    for name,digest in sm["output_sha256"].items():
        if sha256(stats/name)!=digest:
            raise ValueError("M2b hash mismatch")
    files=sorted([*events.glob(f"{year}*.EVA"),*events.glob(f"{year}*.EVN")])
    if len(files)!=30:
        raise ValueError("Expected 30 files")
    halves=defaultdict(list)
    seen=set()
    game=defaultdict(Counter)
    state=defaultdict(Counter)
    errors={}
    for row in chadwick("cwevent",["-y",str(year),"-f",FIELDS,"-x",EXTENDED,*[p.name for p in files]],events):
        p=decode(row)
        gid,eid,inn,bat,s,t,r,later,n,kind,pa,contact,analog,roe,home,away,credits=p
        if (gid,eid) in seen:
            raise ValueError("Duplicate event")
        seen.add((gid,eid))
        halves[gid,inn,bat].append(p)
        side="visitor" if bat else "home"
        game[gid][("home" if bat else "visitor")+"_runs"]+=r
        game[gid][side+"_errors"]+=n
        state[side,s].update(plays=1,error_plays=int(n>0),errors=n,runs=r,
                            runs_on_error_plays=r if n else 0,pa=int(pa),roe=int(roe))
        if n:
            errors[gid,eid]=(home,away,side,s,r,credits)
    old={}
    for r in rows(reference/"error_plays.csv"):
        k=r["game_id"],int(r["event_id"])
        if k in old:
            raise ValueError("Duplicate reference event")
        s=8*int(r["outs"])+int(r["on_first"])+2*int(r["on_second"])+4*int(r["on_third"])
        old[k]=(r["home_team"],r["away_team"],r["fielding_side"],s,int(r["runs_on_play"]),Counter(r["positions"].split(";")))
    if old!=errors or len(seen)!=m["plays"] or len(old)!=m["error_plays"]:
        raise ValueError("M1 error-event parity failed")
    ref=read_gamelog(log)
    if set(ref)!=set(game):
        raise ValueError("Game coverage mismatch")
    for gid,r in ref.items():
        if tuple(game[gid][k] for k in ("visitor_runs","home_runs","visitor_errors","home_errors"))!=r:
            raise ValueError("Game totals mismatch")
    checked=set()
    for r in rows(stats/"states.csv"):
        if r["scope"]!="league" or r["fielding_side"]=="all":
            continue
        s=8*int(r["outs"])+int(r["on_first"])+2*int(r["on_second"])+4*int(r["on_third"])
        k=r["fielding_side"],s
        if k in checked or any(state[k][f]!=int(r[f]) for f in ("plays","error_plays","errors","runs","runs_on_error_plays","pa","roe")):
            raise ValueError("M2b state parity failed")
        checked.add(k)
    if len(checked)!=48:
        raise ValueError("Incomplete state parity")
    metadata={}
    with log.open(encoding="latin-1",newline="") as f:
        for r in csv.reader(f):
            if r:
                metadata[r[6]+r[0]+r[1]]=(r[6],r[3],r[16])
    if output.exists():
        raise FileExistsError(output)
    output.mkdir(parents=True)
    excluded=Counter()
    def event_rows():
        for k,ps in sorted(halves.items()):
            ps.sort(key=lambda p:p[1])
            complete=validate_half(ps)
            eligible=complete and k[1]<=9
            if not eligible:
                excluded["extra_inning" if k[1]>9 else "incomplete_regulation"]+=len(ps)
            for p in ps:
                gid,eid,inn,bat,s,t,r,later,n,kind,pa,contact,analog,roe,home,away,_=p
                if metadata[gid][:2]!=(home,away):
                    raise ValueError("Game log club mismatch")
                yield [year,gid,eid,inn,bat,s,t,r,later,n,kind,int(pa),int(contact),analog,int(roe),home,away,metadata[gid][2],int(eligible)]
    write_csv(output/"events.csv",["season","game","event","inning","bat","s","t","runs","later","errors","type","pa","contact","analogue","roe","home","away","park","re_eligible"],event_rows())
    info=dict(season=year,games=len(game),plays=len(seen),error_plays=len(old),
              excluded_re_plays=dict(excluded),events_sha256=sha256(output/"events.csv"),
              m2b_sha256=sha256(stats/"manifest.json"),gamelog_sha256=sha256(log))
    (output/"manifest.json").write_text(json.dumps(info,indent=2)+"\n")
    print(json.dumps(info,indent=2))


def ratio(a,b):
    return a/b if b else ""


def decomposition(a,b):
    """Exact symmetric decomposition of b-a; unsupported types isolated.

    a,b map types to (plays,error plays).
    """
    na=sum(n for n,e in a.values())
    nb=sum(n for n,e in b.values())
    if not na or not nb:
        raise ValueError("Empty comparison population")
    result=[]
    for k in sorted(a.keys()|b.keys()):
        n,e=a.get(k,(0,0)); m,f=b.get(k,(0,0))
        w,v=n/na,m/nb
        if n and m:
            p,q=e/n,f/m
            composition=(v-w)*(p+q)/2
            within=(v+w)*(q-p)/2
            exclusive=0.
        else:
            p,q=ratio(e,n),ratio(f,m)
            composition=within=0.
            exclusive=f/nb-e/na
        result.append([k,n,e,m,f,p,q,composition,within,exclusive])
    delta=sum(e for n,e in b.values())/nb-sum(e for n,e in a.values())/na
    if not math.isclose(sum(sum(r[-3:]) for r in result),delta,abs_tol=1e-12):
        raise ValueError("Decomposition does not close")
    return delta,result


def series_blocks(meta):
    """Consecutive-date same ordered pair/park blocks, not official series IDs."""
    pairs=defaultdict(list)
    for gid,(home,away,park) in meta.items():
        pairs[gid[3:7],home,away,park].append(gid)
    result={}
    for key,ids in pairs.items():
        previous=None
        block=0
        for gid in sorted(ids,key=lambda x:x[3:]):
            day=datetime.strptime(gid[3:11],"%Y%m%d").date()
            if previous is None or (day-previous).days>1:
                block+=1
            result[gid]=(*key,block)
            previous=day
    return result


def clustered_contrast(counts,meta):
    # counts = game -> [empty N,empty E,first N,first E]
    n,e,m,f=map(sum,zip(*counts.values()))
    p,q=e/n,f/m
    u={gid:(v[3]-q*v[2])/m-(v[1]-p*v[0])/n for gid,v in counts.items()}
    blocks=series_blocks(meta)
    series=Counter()
    teams=Counter()
    pairs=Counter()
    for gid,x in u.items():
        series[blocks[gid]]+=x
        # Across seasons, OAK and ATH are one franchise.
        pair=tuple(sorted("ATH" if t=="OAK" else t for t in meta[gid][:2]))
        for team in pair:
            teams[team]+=x
        pairs[pair]+=x
    def var(values):
        return len(values)/(len(values)-1)*sum(x*x for x in values)
    vg=var(list(u.values())); vs=var(list(series.values()))
    # Dyadic sandwich: count every pair of games sharing a club once.
    # No small-cluster correction; may be negative. Sensitivity only.
    vd=sum(x*x for x in teams.values())-sum(x*x for x in pairs.values())
    ans=[]
    for name,v,k in (("game",vg,len(u)),("schedule_block",vs,len(series)),("shared_franchise",vd,len(teams))):
        se=math.sqrt(v) if v>=0 else ""
        ans.append([name,k,q-p,v,se,q-p-1.96*se if se!="" else "",q-p+1.96*se if se!="" else ""])
    # Leave-one-franchise-out estimates, a descriptive influence diagnostic.
    leave=[]
    for team in sorted(teams):
        a,b,c,d=map(sum,zip(*(v for gid,v in counts.items()
                           if team not in ["ATH" if t=="OAK" else t for t in meta[gid][:2]])))
        leave.append([team,d/c-b/a])
    return ans,leave


def re_model(edges,future):
    """Observed expectancy and fitted Markov expectancy are distinct.

    Edge value records: count, runs on play, sum of later runs.
    Exact suffix conservation uses edge-conditional later runs, not
    the marginal expectancy at the successor state.
    """
    exp={s:future[s][1]/future[s][0] for s in STATES}
    exp[TERMINAL]=0.
    totals=defaultdict(lambda:[0,0])
    for (s,t,e),(n,r,later) in edges.items():
        totals[s][0]+=n
        totals[s][1]+=r+later
        if t==TERMINAL and later:
            raise ValueError("Terminal edge has future runs")
    if any(tuple(totals[s])!=tuple(future[s]) for s in STATES):
        raise ValueError("Suffix conservation failed")
    # Empirical P and mean rewards for a fitted absorbing Markov chain.
    # Solve (I-P)R = reward, pivoting to avoid avoidable roundoff.
    matrix=[[float(i==j) for j in STATES]+[0.] for i in STATES]
    for (s,t,e),(n,r,later) in edges.items():
        if t!=TERMINAL:
            matrix[s][t]-=n/future[s][0]
        matrix[s][-1]+=r/future[s][0]
    for i in STATES:
        pivot=max(range(i,24),key=lambda k:abs(matrix[k][i]))
        if abs(matrix[pivot][i])<1e-12:
            raise ValueError("Singular fitted Markov system")
        matrix[i],matrix[pivot]=matrix[pivot],matrix[i]
        d=matrix[i][i]
        matrix[i]=[x/d for x in matrix[i]]
        for j in STATES:
            if i!=j:
                a=matrix[j][i]
                matrix[j]=[x-a*y for x,y in zip(matrix[j],matrix[i])]
    fitted={s:matrix[s][-1] for s in STATES}
    fitted[TERMINAL]=0.
    residual=defaultdict(float)
    fit_residual=defaultdict(float)
    for (s,t,e),(n,r,later) in edges.items():
        residual[s]+=r+n*(exp[t]-exp[s])
        fit_residual[s]+=r+n*(fitted[t]-fitted[s])
    if max(abs(fit_residual[s])/future[s][0] for s in STATES)>1e-10:
        raise ValueError("Fitted Markov Bellman residual failed")
    return exp,fitted,{s:residual[s]/future[s][0] for s in STATES}


def analyze(output,inputs):
    output=Path(output)
    manifests=[]
    cells=defaultdict(lambda:[0,0])
    analog=defaultdict(lambda:[0,0,0])
    gamecounts=defaultdict(lambda:[0,0,0,0])
    meta={}
    edges=defaultdict(lambda:[0,0,0])
    future=defaultdict(lambda:[0,0])
    eligible_errors=Counter()
    totals=Counter()
    for folder in map(Path,inputs):
        m=json.loads((folder/"manifest.json").read_text())
        if sha256(folder/"events.csv")!=m["events_sha256"]:
            raise ValueError("Event hash mismatch")
        year=m["season"]
        if year in [x["season"] for x in manifests]:
            raise ValueError("Duplicate season")
        manifests.append(m)
        count=Counter()
        for r in rows(folder/"events.csv"):
            y=int(r["season"]); s=int(r["s"]); t=int(r["t"])
            runs,later,n=map(int,(r["runs"],r["later"],r["errors"]))
            e=int(n>0); gid=r["game"]; kind=r["type"]
            if y!=year or s not in STATES or t not in range(25) or kind not in TYPES:
                raise ValueError("Bad event record")
            count["plays"]+=1; count["error_plays"]+=e
            meta[gid]=(r["home"],r["away"],r["park"])
            g=gamecounts[gid]
            if s%8 in (0,1):
                off=2*(s%8);g[off]+=1;g[off+1]+=e
            for label in (str(y),"pooled"):
                a=cells[label,s,kind]; a[0]+=1;a[1]+=e
                if r["analogue"]:
                    a=analog[label,s,r["analogue"]];a[0]+=1;a[1]+=int(r["roe"]);a[2]+=e
                if r["re_eligible"]=="1":
                    f=future[label,s];f[0]+=1;f[1]+=runs+later
                    a=edges[label,s,t,e];a[0]+=1;a[1]+=runs;a[2]+=later
                    eligible_errors[label]+=e
        if any(count[k]!=m[k] for k in ("plays","error_plays")):
            raise ValueError("Extract totals mismatch")
        totals.update(count)
    labels=[str(m["season"]) for m in sorted(manifests,key=lambda m:m["season"])]+["pooled"]
    output.mkdir(parents=True,exist_ok=False)
    write_csv(output/"type_state.csv",["season","state","type","plays","error_plays","risk"],
        ([y,s,k,*cells[y,s,k],ratio(cells[y,s,k][1],cells[y,s,k][0])]
         for y in labels for s in STATES for k in TYPES))
    write_csv(output/"out_type_analogue.csv",["season","state","type","events","primary_roe","error_plays","roe_rate"],
        ([*k,*a,ratio(a[1],a[0])] for k,a in sorted(analog.items())))
    occupancy=[]
    for y in labels:
        for o in range(3):
            for population,types in (("all",TYPES),("batter",TYPES[:-1]),("contact",TYPES[:3])):
                for label,bs in (("empty",[0]),("occupied",range(1,8)),("lone_first",[1])):
                    n,e=map(sum,zip(*(cells[y,8*o+b,k] for b in bs for k in types)))
                    occupancy.append([y,o,population,label,n,e,ratio(e,n)])
    write_csv(output/"occupancy_risks.csv",["season","outs","population","occupancy","plays","error_plays","risk"],occupancy)
    decomp=[];summary=[]
    for y in labels:
        for o in ("all",0,1,2):
            outs=range(3) if o=="all" else [o]
            a={k:tuple(map(sum,zip(*(cells[y,8*i,k] for i in outs)))) for k in TYPES}
            b={k:tuple(map(sum,zip(*(cells[y,8*i+1,k] for i in outs)))) for k in TYPES}
            delta,parts=decomposition(a,b)
            decomp.extend([y,o,*r] for r in parts)
            summary.append([y,o,delta,*[sum(r[j] for r in parts) for j in (-3,-2,-1)]])
    write_csv(output/"decomposition.csv",["season","outs","type","empty_n","empty_e","first_n","first_e","empty_risk","first_risk","composition","within_type","exclusive_support"],decomp)
    write_csv(output/"decomposition_summary.csv",["season","outs","difference","composition","within_type","exclusive_support"],summary)
    robust,leave=clustered_contrast(gamecounts,meta)
    write_csv(output/"dependence.csv",["method","clusters","difference","variance","se","ci_low","ci_high"],robust)
    write_csv(output/"leave_franchise_out.csv",["omitted_franchise","difference"],leave)
    # Mantel-Haenszel common risk ratio, stratified by year, outs, type.
    # Only shared support; zero error cells allowed, zero exposure excluded.
    mh_num=mh_den=0.;support=excluded=0
    for y in labels[:-1]:
        for o in range(3):
            for k in TYPES:
                n,e=cells[y,8*o,k];m,f=cells[y,8*o+1,k]
                if n and m:
                    mh_num+=f*n/(n+m);mh_den+=e*m/(n+m);support+=1
                else:
                    excluded+=1
    re_rows=[]; edge_rows=[]; value_rows=[]
    for y in labels:
        es={(s,t,e):v for (label,s,t,e),v in edges.items() if label==y}
        fs={s:future[y,s] for s in STATES}
        re,fitted,residual=re_model(es,fs)
        for s in STATES:
            re_rows.append([y,s,*fs[s],re[s],fitted[s],residual[s]])
        for (s,t,e),(n,r,later) in sorted(es.items()):
            edge_rows.append([y,s,t,e,n,r,later,r/n+re[t]-re[s]])
        for e in (0,1):
            n=sum(v[0] for k,v in es.items() if k[2]==e)
            r=sum(v[1] for k,v in es.items() if k[2]==e)
            val=sum(v[1]+v[0]*(re[k[1]]-re[k[0]]) for k,v in es.items() if k[2]==e)
            value_rows.append([y,e,n,r,r/n,val,val/n])
    write_csv(output/"run_expectancy.csv",["season","state","plays","future_runs_including_play","re","markov_re","empirical_bellman_residual"],re_rows)
    write_csv(output/"transitions.csv",["season","start","end","error","plays","runs","later_runs","mean_re24"],edge_rows)
    write_csv(output/"re24_summary.csv",["season","error","plays","runs","mean_immediate_runs","sum_re24","mean_re24"],value_rows)
    info=dict(seasons=labels[:-1],games=len(meta),plays=totals["plays"],error_plays=totals["error_plays"],
        pooled_decomposition=summary[-4],pooled_dependence=robust,
        leave_franchise_out_range=[min(r[1] for r in leave),max(r[1] for r in leave)],
        mh_risk_ratio=ratio(mh_num,mh_den),mh_supported_strata=support,mh_unsupported_strata=excluded,
        pooled_re24=value_rows[-2:],pooled_re=[r for r in re_rows if r[0]=="pooled"],
        pooled_occupancy=[r for r in occupancy if r[0]=="pooled"],
        inputs=manifests,output_sha256={p.name:sha256(p) for p in sorted(output.glob("*.csv"))})
    (output/"manifest.json").write_text(json.dumps(info,indent=2)+"\n")
    print(json.dumps(info,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("extract");a.add_argument("year",type=int)
    for name in ("events","log","reference","stats","output"):
        a.add_argument(name,type=Path)
    b=sub.add_parser("analyze");b.add_argument("output",type=Path);b.add_argument("inputs",nargs="+",type=Path)
    a=p.parse_args()
    if a.cmd=="extract":
        extract(a.year,a.events,a.log,a.reference,a.stats,a.output)
    else:
        analyze(a.output,a.inputs)
