#!/usr/bin/env python3
"""M2c: game-clustered comparisons of MLB error-event rates.

Copyright David Joyner, 2026. Modified BSD license (see README).
Only standard-library Python; Chadwick is required for raw extraction.
"""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path

from export_errors import STATES, chadwick, read_gamelog, sha256, write_csv
from season_stats import FIELDS, EXTENDED, CORE, decode, rows, STATE_FIELDS

# per-game/state sufficient statistics; no individual player identifiers.
METRICS = ["plays","error_plays","scoring_plays","scoring_error_plays",
           "runs","runs_on_error_plays","pa","pa_error_plays"]
INDEX = {s:i for i,s in enumerate(STATES)}
EMPTY = [i for i,s in enumerate(STATES) if s[1:]==(0,0,0)]
FIRST = [i for i,s in enumerate(STATES) if s[1:]==(1,0,0)]
Z = 1.959963984540054


def extract(year,events,gamelog,reference,stats,output):
    events,reference,stats,gamelog,output=map(Path,(events,reference,stats,gamelog,output))
    events=events.resolve()
    m=json.loads((reference/"manifest.json").read_text())
    sm=json.loads((stats/"manifest.json").read_text())
    if m["season"]!=year or sm["season"]!=year or sm["reference_manifest_sha256"]!=sha256(reference/"manifest.json"):
        raise ValueError("Season or reference manifest mismatch")
    if m["gamelog_sha256"]!=sha256(gamelog):
        raise ValueError("Game-log hash mismatch")
    for name,digest in m["input_sha256"].items():
        if sha256(events/name)!=digest:
            raise ValueError(f"Input hash mismatch: {name}")
    for name,digest in sm["output_sha256"].items():
        if sha256(stats/name)!=digest:
            raise ValueError(f"M2b hash mismatch: {name}")
    files=sorted([*events.glob(f"{year}*.EVA"),*events.glob(f"{year}*.EVN")])
    if len(files)!=30:
        raise ValueError("Expected 30 event files")
    cluster=defaultdict(Counter)
    state=defaultdict(Counter)
    game=defaultdict(Counter)
    error_keys={}
    seen=set()
    for row in chadwick("cwevent",["-y",str(year),"-f",FIELDS,"-x",EXTENDED,
                                  *[p.name for p in files]],events):
        gid,eid,home,away,fielding,side,s,c,credits=decode(row)
        if (gid,eid) in seen:
            raise ValueError("Duplicate event")
        seen.add((gid,eid))
        cluster[gid,s].update({k:c[k] for k in METRICS if k!="pa_error_plays"})
        cluster[gid,s]["pa_error_plays"]+=int(c["pa"] and c["error_plays"])
        state[side,s].update(c)
        game[gid][side+"_errors"]+=c["errors"]
        game[gid][("home" if side=="visitor" else "visitor")+"_runs"]+=c["runs"]
        if credits:
            error_keys[gid,eid]=(fielding,side,s,c["runs_on_error_plays"],Counter(credits))
    ref=read_gamelog(gamelog)
    if set(ref)!=set(game):
        raise ValueError("Game coverage mismatch")
    for gid,r in ref.items():
        if tuple(game[gid][k] for k in ("visitor_runs","home_runs","visitor_errors","home_errors"))!=r:
            raise ValueError(f"Game totals mismatch: {gid}")
    old={}
    for r in rows(reference/"error_plays.csv"):
        key=r["game_id"],int(r["event_id"])
        if key in old:
            raise ValueError("Duplicate M1 error detail")
        old[key]=(r["fielding_team"],r["fielding_side"],
                  tuple(int(r[f]) for f in STATE_FIELDS),int(r["runs_on_play"]),
                  Counter(r["positions"].split(";")))
    if old!=error_keys or len(seen)!=m["plays"] or len(old)!=m["error_plays"]:
        raise ValueError("M1 event parity mismatch")
    checked=set()
    for r in rows(stats/"states.csv"):
        if r["scope"]!="league" or r["fielding_side"]=="all":
            continue
        k=r["fielding_side"],tuple(int(r[f]) for f in STATE_FIELDS)
        if k in checked or any(state[k][f]!=int(r[f]) for f in CORE):
            raise ValueError(f"M2b state mismatch: {k}")
        checked.add(k)
    if len(checked)!=48:
        raise ValueError("Incomplete M2b league state table")
    if output.exists():
        raise FileExistsError(output)
    output.mkdir(parents=True)
    write_csv(output/"game_states.csv",["season","game_id",*STATE_FIELDS,*METRICS],
              ([year,gid,*s,*[c[k] for k in METRICS]]
               for (gid,s),c in sorted(cluster.items())))
    info=dict(season=year,games=len(game),plays=len(seen),error_plays=len(old),
              m2b_manifest_sha256=sha256(stats/"manifest.json"),
              gamelog_sha256=sha256(gamelog),
              game_states_sha256=sha256(output/"game_states.csv"))
    (output/"manifest.json").write_text(json.dumps(info,indent=2)+"\n")
    return info


def load(directory):
    m=json.loads((directory/"manifest.json").read_text())
    path=directory/"game_states.csv"
    if sha256(path)!=m["game_states_sha256"]:
        raise ValueError("Cluster table hash mismatch")
    games={}
    seen=set()
    for r in rows(path):
        gid=r["game_id"]
        s=tuple(int(r[f]) for f in STATE_FIELDS)
        if int(r["season"])!=m["season"] or (gid,s) in seen:
            raise ValueError("Duplicate or wrong season game-state row")
        seen.add((gid,s))
        c=[int(r[k]) for k in METRICS]
        n,e,q,qe,rr,re,pa,pe=c
        if not (0<=qe<=e<=n and 0<=q-qe<=n-e and qe<=q<=n
                and 0<=re<=rr and 0<=pe<=min(pa,e) and pa-pe<=n-e):
            raise ValueError("Impossible event counts")
        games.setdefault(gid,[[0]*len(METRICS) for _ in STATES])[INDEX[s]]=c
    data=list(games.values())
    if len(data)!=m["games"] or sum(c[0] for g in data for c in g)!=m["plays"] or sum(c[1] for g in data for c in g)!=m["error_plays"]:
        raise ValueError("Cluster totals mismatch")
    return m,data


def components(games,num,den):
    """Ratio estimates and game influence vectors for each state.

    num/den are metric indices or functions of a count vector.
    """
    nfun=(lambda c:c[num]) if isinstance(num,int) else num
    dfun=(lambda c:c[den]) if isinstance(den,int) else den
    ns=[sum(nfun(g[i]) for g in games) for i in range(24)]
    ds=[sum(dfun(g[i]) for g in games) for i in range(24)]
    if min(ds)<=0:
        raise ValueError("A state has no observations for this estimand")
    p=[n/d for n,d in zip(ns,ds)]
    influence=[[(nfun(c)-p[i]*dfun(c))/ds[i] for i,c in enumerate(g)] for g in games]
    return p,influence,ns,ds


def covariance(influence):
    g=len(influence)
    if g<2:
        raise ValueError("Require at least two games")
    d=len(influence[0])
    return [[g/(g-1)*sum(v[i]*v[j] for v in influence)
             for j in range(d)] for i in range(d)]


def dot(x,y):
    return sum(a*b for a,b in zip(x,y))


def quad(cov,w):
    return max(0.0,sum(w[i]*dot(cov[i],w) for i in range(len(w))))


def contrast(p,cov,w):
    est=dot(p,w)
    se=math.sqrt(quad(cov,w))
    return est,se,est-Z*se,est+Z*se


def scalar_ratio(games,num,den):
    x=[num(g) for g in games]
    y=[den(g) for g in games]
    d=sum(y)
    if d<=0 or len(games)<2:
        raise ValueError("Invalid scalar denominator")
    p=sum(x)/d
    u=[(a-p*b)/d for a,b in zip(x,y)]
    se=math.sqrt(len(games)/(len(games)-1)*sum(v*v for v in u))
    return p,se,p-Z*se,p+Z*se


def chisq_sf(x,df):
    """Chi-square survival function for positive integer df."""
    if df<1 or x<0:
        raise ValueError("Invalid chi-square arguments")
    if x==0:
        return 1.0
    z=x/2
    if df%2:
        a=.5
        q=math.erfc(math.sqrt(z))
    else:
        a=1.
        q=math.exp(-z)
    while a<df/2:
        q+=math.exp(a*math.log(z)-z-math.lgamma(a+1))
        a+=1
    return min(1.,q)


def wald(v,cov):
    """Full-rank Wald statistic, Cholesky solve; fail on singular covariance."""
    d=len(v)
    l=[[0.]*d for _ in range(d)]
    for i in range(d):
        for j in range(i+1):
            x=cov[i][j]-sum(l[i][k]*l[j][k] for k in range(j))
            if i==j:
                if x<=0:
                    raise ValueError("Singular Wald covariance; no test reported")
                l[i][j]=math.sqrt(x)
            else:
                l[i][j]=x/l[j][j]
    u=[]
    for i in range(d):
        u.append((v[i]-dot(l[i][:i],u))/l[i][i])
    stat=dot(u,u)
    return stat,d,chisq_sf(stat,d)


def differences(p,cov):
    return ([p[i]-p[0] for i in range(1,len(p))],
            [[cov[i][j]-cov[i][0]-cov[0][j]+cov[0][0]
              for j in range(1,len(p))] for i in range(1,len(p))])


def independent_equal(vectors,covs):
    """Equality across independent groups, with first group as reference."""
    d=len(vectors[0])
    k=len(vectors)
    v=[vectors[i][a]-vectors[0][a] for i in range(1,k) for a in range(d)]
    cov=[[covs[0][a][b]+(covs[i][a][b] if i==j else 0.)
          for j in range(1,k) for b in range(d)]
         for i in range(1,k) for a in range(d)]
    return wald(v,cov)


def sum_indices(g,indices,metric):
    return sum(g[i][metric] for i in indices)


def estimate_population(label,games,weights):
    p,u,e,n=components(games,1,0)
    cov=covariance(u)
    # Sensitivity: error events which are batter events, not all errors.
    pa,pu,pe,pn=components(games,7,6)
    pcov=covariance(pu)
    state_rows=[]
    for i,s in enumerate(STATES):
        se=math.sqrt(cov[i][i])
        pse=math.sqrt(pcov[i][i])
        state_rows.append([label,*s,n[i],e[i],p[i],se,p[i]-Z*se,p[i]+Z*se,
                           pn[i],pe[i],pa[i],pse,pa[i]-Z*pse,pa[i]+Z*pse])
    # Original book's Uniformity Hypothesis concerns state exposure,
    # not equal conditional error probabilities.
    exposure=scalar_ratio(games,lambda g:sum_indices(g,EMPTY,0),
                          lambda g:sum_indices(g,FIRST,0))
    empty=scalar_ratio(games,lambda g:sum_indices(g,EMPTY,1),
                       lambda g:sum_indices(g,EMPTY,0))
    first=scalar_ratio(games,lambda g:sum_indices(g,FIRST,1),
                       lambda g:sum_indices(g,FIRST,0))
    # Delta-method contrast using the same game clusters in both groups.
    en=sum(sum_indices(g,EMPTY,0) for g in games)
    fn=sum(sum_indices(g,FIRST,0) for g in games)
    uu=[(sum_indices(g,FIRST,1)-first[0]*sum_indices(g,FIRST,0))/fn
        -(sum_indices(g,EMPTY,1)-empty[0]*sum_indices(g,EMPTY,0))/en for g in games]
    delta=first[0]-empty[0]
    se=math.sqrt(len(games)/(len(games)-1)*sum(x*x for x in uu))
    crude=scalar_ratio(games,lambda g:sum(c[1] for c in g),lambda g:sum(c[0] for c in g))
    standardized=contrast(p,cov,weights)
    # Scoring on error vs non-error plays, directly standardized to
    # the same state weights; no causal interpretation.
    ep,eu,_,_=components(games,3,1)
    np,nu,_,_=components(games,lambda c:c[2]-c[3],lambda c:c[0]-c[1])
    rd=dot(weights,[a-b for a,b in zip(ep,np)])
    vu=[dot(weights,[a-b for a,b in zip(x,y)]) for x,y in zip(eu,nu)]
    rse=math.sqrt(len(games)/(len(games)-1)*sum(v*v for v in vu))
    scoring=[dot(weights,ep),dot(weights,np),rd,rse,rd-Z*rse,rd+Z*rse]
    return dict(state_rows=state_rows,p=p,cov=cov,pa=pa,pcov=pcov,
                exposure=exposure,empty=empty,first=first,contrast=(delta,se,delta-Z*se,delta+Z*se),
                crude=crude,standardized=standardized,scoring=scoring)


def holm(pvalues):
    result=[0.]*len(pvalues)
    largest=0.
    for rank,i in enumerate(sorted(range(len(pvalues)),key=lambda i:pvalues[i])):
        largest=max(largest,min(1.,(len(pvalues)-rank)*pvalues[i]))
        result[i]=largest
    return result


def analyze(output,inputs):
    loaded=[load(Path(p)) for p in inputs]
    loaded.sort(key=lambda x:x[0]["season"])
    if len(loaded)<2 or len({m["season"] for m,_ in loaded})!=len(loaded):
        raise ValueError("Need distinct seasons")
    years=[str(m["season"]) for m,_ in loaded]
    pooled=[g for _,gs in loaded for g in gs]
    n=[sum(g[i][0] for g in pooled) for i in range(24)]
    weights=[x/sum(n) for x in n]
    estimates={label:estimate_population(label,gs,weights)
               for label,gs in [(str(m["season"]),gs) for m,gs in loaded]+[("pooled",pooled)]}
    tests=[]
    # Three primary tests specified before reading the outcomes.
    x=estimates["pooled"]
    tests.append(("pooled_equal_24_state_error_rates",*wald(*differences(x["p"],x["cov"]))))
    tests.append(("equal_season_standardized_error_rates",*independent_equal(
        [[estimates[y]["standardized"][0]] for y in years],
        [[[estimates[y]["standardized"][1]**2]] for y in years])))
    diffs=[differences(estimates[y]["p"],estimates[y]["cov"]) for y in years]
    tests.append(("equal_additive_state_contrasts_across_seasons",
                  *independent_equal([v for v,c in diffs],[c for v,c in diffs])))
    adjusted=holm([t[-1] for t in tests])
    output=Path(output)
    if output.exists():
        raise FileExistsError(output)
    output.mkdir(parents=True)
    write_csv(output/"primary_tests.csv",["hypothesis","wald_chisq","df","p","holm_p"],
              ([*t,a] for t,a in zip(tests,adjusted)))
    write_csv(output/"state_rates.csv",["season",*STATE_FIELDS,"plays","error_plays",
        "rate","se","ci_low","ci_high","pa","pa_error_plays","pa_rate","pa_se","pa_ci_low","pa_ci_high"],
        (r for v in estimates.values() for r in v["state_rows"]))
    write_csv(output/"standardized_rates.csv",["season","crude","crude_se","crude_low","crude_high",
        "standardized","standardized_se","standardized_low","standardized_high"],
        ([y,*v["crude"],*v["standardized"]] for y,v in estimates.items()))
    write_csv(output/"empty_vs_first.csv",["season","exposure_ratio","exposure_se","exposure_low",
        "exposure_high","empty_rate","empty_se","empty_low","empty_high","first_rate","first_se",
        "first_low","first_high","first_minus_empty","difference_se","difference_low","difference_high"],
        ([y,*v["exposure"],*v["empty"],*v["first"],*v["contrast"]] for y,v in estimates.items()))
    write_csv(output/"scoring_association.csv",["season","standardized_error_scoring_probability",
        "standardized_nonerror_scoring_probability","difference","se","ci_low","ci_high"],
        ([y,*v["scoring"]] for y,v in estimates.items()))
    write_csv(output/"state_weights.csv",[*STATE_FIELDS,"pooled_exposure","weight"],
              ([*s,n[i],weights[i]] for i,s in enumerate(STATES)))
    sensitivity=wald(*differences(x["pa"],x["pcov"]))
    ranking=sorted(x["state_rows"],key=lambda r:r[7])
    info=dict(years=years,games=len(pooled),plays=sum(n),
        primary_tests=[dict(hypothesis=t[0],statistic=t[1],df=t[2],p=t[3],holm_p=a)
                       for t,a in zip(tests,adjusted)],
        pa_only_sensitivity=dict(statistic=sensitivity[0],df=sensitivity[1],p=sensitivity[2]),
        pooled_lowest_state=ranking[0],pooled_highest_state=ranking[-1],
        populations={y:{k:v[k] for k in ("exposure","empty","first","contrast","crude","standardized","scoring")}
                     for y,v in estimates.items()},
        input_manifests=[m for m,_ in loaded],
        output_sha256={p.name:sha256(p) for p in sorted(output.glob("*.csv"))})
    (output/"manifest.json").write_text(json.dumps(info,indent=2)+"\n")
    print(json.dumps(info,indent=2))
    return info


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("extract")
    a.add_argument("year",type=int)
    for key in ("events","gamelog","reference","stats","output"):
        a.add_argument(key,type=Path)
    b=sub.add_parser("analyze")
    b.add_argument("output",type=Path)
    b.add_argument("inputs",nargs="+",type=Path)
    args=parser.parse_args()
    if args.cmd=="extract":
        extract(args.year,args.events,args.gamelog,args.reference,args.stats,args.output)
    else:
        analyze(args.output,args.inputs)
