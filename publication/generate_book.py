#!/usr/bin/env python3
"""Generate the M4d book-only fragments from verified M2c and M4b outputs."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
import re as regex
from pathlib import Path

if __package__:
    from .referee_diagnostics import diagnostics
    from .generate import generate, verified, table, num, f, pct, sha, BASES
else:
    from referee_diagnostics import diagnostics
    from generate import generate, verified, table, num, f, pct, sha, BASES

def rows(p):
    with p.open(newline="", encoding="utf-8") as handle:
        yield from csv.DictReader(handle)

def require(ok, message):
    if not ok:
        raise ValueError(message)

def near(a,b):
    require(math.isclose(float(a),float(b),rel_tol=1e-10,abs_tol=1e-10),
            f"Numeric disagreement: {a} vs {b}")

def state(s):
    s=int(s)
    if s==24:
        return r"$\partial$"
    return "$("+",".join(map(str,(s//8,s%2,(s//2)%2,(s//4)%2)))+")$"

def build(m2,m4,out):
    m2,m4,out=map(Path,(m2,m4,out))
    dm=verified(m2/"database",("summary.csv","states.csv","positions.csv","rankings.csv","league_statistics.csv"))
    cm=verified(m2/"comparisons")
    # M4b includes the filename re24_summary.csv, whose digits are
    # outside the intentionally narrower M3 filename whitelist.
    rm=json.loads((m4/"robustness/manifest.json").read_text())
    required={"run_expectancy.csv","re24_summary.csv","transitions.csv","occupancy_risks.csv",
              "decomposition_summary.csv","dependence.csv","type_state.csv",
              "out_type_analogue.csv","leave_franchise_out.csv"}
    require(required<=set(rm["output_sha256"]),"Missing M4b output hashes")
    for name,digest in rm["output_sha256"].items():
        require(regex.fullmatch(r"[a-z_0-9]+\.csv",name) is not None and
                sha(m4/"robustness"/name)==digest,f"M4b input hash mismatch: {name}")
    require(sha(m2/"database/manifest.json")==sha(m4/"database/manifest.json"),
            "M2c and M4b season database provenance differs")
    years=[str(x["season"]) for x in dm["seasons"]]
    require(years==["2023","2024","2025","2026"],"This edition requires the specified four years")
    require(years==cm["years"]==rm["seasons"],"Season mismatch")
    for k in ("games","plays","error_plays"):
        require(rm[k]==sum(x[k] for x in dm["seasons"]),f"Population mismatch: {k}")
    require(cm["games"]==rm["games"] and cm["plays"]==rm["plays"],"M2c/M4b totals differ")
    robust=m4/"robustness"
    re={int(r["state"]):r for r in rows(robust/"run_expectancy.csv") if r["season"]=="pooled"}
    require(set(re)==set(range(24)),"Missing RE state")
    rv={int(r["error"]):r for r in rows(robust/"re24_summary.csv") if r["season"]=="pooled"}
    require(set(rv)=={0,1},"Missing RE label")
    d=next(r for r in rows(robust/"decomposition_summary.csv") if r["season"]=="pooled" and r["outs"]=="all")
    near(float(d["composition"])+float(d["within_type"])+float(d["exclusive_support"]),d["difference"])
    dep=list(rows(robust/"dependence.csv"))
    occ={(int(r["outs"]),r["occupancy"]):r for r in rows(robust/"occupancy_risks.csv") if r["season"]=="pooled" and r["population"]=="contact"}
    # Event-logging diagnostic: compare all empty-base non-batter
    # events with the exact M1 error ledger and verify foul-error coding.
    empty_nonbatter=0
    cells={(r["season"],int(r["state"]),r["type"]):(int(r["plays"]),int(r["error_plays"]))
           for r in rows(robust/"type_state.csv")}
    mh_num=mh_den=0.
    mh_support=0
    for y in years:
        for o in range(3):
            for k in ("ground","air","contact_unknown","strikeout","other_batter"):
                n,e=cells[y,8*o,k]; m,h=cells[y,8*o+1,k]
                if n and m:
                    mh_num+=h*n/(n+m)
                    mh_den+=e*m/(n+m)
                    mh_support+=1
    # Independent flow/arrival audit from all eligible events, not the
    # recorded M4c JSON. Verify original file hashes and every path.
    audits={}
    trace=[]
    for item in rm["inputs"]:
        y=str(item["season"])
        path=m4/"robustness-input"/y/"events.csv"
        require(sha(path)==item["events_sha256"],f"Event hash mismatch: {y}")
        require(item["m2b_sha256"]==sha(m4/"statistics"/y/"manifest.json"),"M4b provenance mismatch")
        a=Counter(); arr=defaultdict(Counter); last=None; key=None; seen=set()
        ledger={(r["game_id"],r["event_id"]):r["event"] for r in rows(m2/"results"/y/"error_plays.csv")}
        for r in rows(path):
            a["all"]+=1
            a["all_errors"]+=int(int(r["errors"])>0)
            if int(r["s"])%8==0 and r["type"]=="runner_only":
                require(int(r["errors"])>0 and ledger.get((r["game"],r["event"]),"").startswith("FLE"),
                        "Empty-base non-batter event is not a foul error; review prose")
                empty_nonbatter+=1
            if r["game"]=="BAL202304070" and len(trace)<9:
                trace.append(r)
            if r["re_eligible"]!="1":
                continue
            k=tuple(r[x] for x in ("game","inning","bat"))
            if k!=key:
                require(last is None or last["t"]=="24","Incomplete eligible path")
                require(k not in seen and r["s"]=="0" and 1<=int(r["inning"])<=9,
                        "Invalid eligible start")
                seen.add(k); a["halves"]+=1; key=k; last=None
            if last:
                require(last["t"]==r["s"] and int(last["event"])<int(r["event"]),"Invalid adjacency")
                require(int(last["later"])==int(r["runs"])+int(r["later"]),"Suffix mismatch")
                if last["s"]=="0" and r["s"]=="1":
                    require(last["runs"]=="0","Unexpected scoring arrival")
                    label=int(int(last["errors"])>0)
                    arr[label]["n"]+=1; arr[label]["r"]+=int(r["runs"])+int(r["later"])
            a["eligible"]+=1; a["runs"]+=int(r["runs"]); a["errors"]+=int(int(r["errors"])>0)
            last=r
        require(last and last["t"]=="24" and last["later"]=="0","Invalid final path")
        require(a["all"]==item["plays"] and a["all_errors"]==item["error_plays"],"M4b event counts differ")
        audits[y]=(a,arr)
    require(set(audits)==set(years),"Missing audited seasons")
    total=sum((a for a,arr in audits.values()),Counter())
    arr={e:sum((a[e] for _,a in audits.values()),Counter()) for e in (0,1)}
    require(total["eligible"]==sum(int(r["plays"]) for r in rv.values()),"RE population mismatch")
    require(total["runs"]==sum(int(r["runs"]) for r in rv.values()),"RE runs mismatch")
    require(total["errors"]==int(rv[1]["plays"]),"RE errors mismatch")
    near(total["runs"]/total["halves"],re[0]["markov_re"])
    near(sum(float(r["sum_re24"]) for r in rv.values()),total["runs"]-total["halves"]*float(re[0]["re"]))
    require(len(trace)==9,"Missing home-opener trace")
    # Check the documented self-loop against the M1 validated error ledger.
    erows=[r for r in rows(m2/"results/2023/error_plays.csv") if r["game_id"]=="BAL202306230" and r["event"]=="FLE7"]
    require(len(erows)==1,"Missing or ambiguous FLE7 example")
    er=erows[0]
    require(all(int(er[k])==0 for k in ("outs","on_first","on_second","on_third","outs_on_play","end_base_mask","runs_on_play")),
            "FLE7 no longer a self-loop")
    extra=diagnostics(m2,m4,years,cells,rows,sha,require,rm)
    near(sum(extra["split"]),d["difference"])
    near(extra["initial"]["r"]/extra["initial"]["n"],re[0]["markov_re"])
    require(extra["initial"]["n"]+extra["revisit"]["n"]==int(re[0]["plays"]),"Initial-state visit count mismatch")
    # Use the unchanged M3 generator for all existing publication data.
    generate(m2/"database",m2/"comparisons",out)
    book=out/"book"
    book.mkdir()
    def emit(name,body):
        (book/name).write_text("% Generated by generate_book.py; do not edit.\n"+body,encoding="utf-8")
    macros={
      "SplitRunner":pct(extra["split"][0],5),"SplitBatter":pct(extra["split"][1],5),
      "SplitTotal":pct(sum(extra["split"]),5),
      "BatterDifference":pct(extra["batter"][0]),"BatterComposition":pct(extra["batter"][1]),"BatterWithin":pct(extra["batter"][2]),
      "ContactDifference":pct(extra["contact"][0]),"ContactComposition":pct(extra["contact"][1]),"ContactWithin":pct(extra["contact"][2]),
      "InterferenceN":num(extra["interference"]["all"]),"InterferenceShare":pct(extra["interference"]["all"]/rm["error_plays"],1)+r"\%",
      "InterferenceArrivals":num(extra["interference"]["arrival"]),
      "NoInterferenceDifference":pct(extra["no_interference_difference"]),"NoInterferenceRatio":f(extra["no_interference_ratio"],2),
      "ArrivalSE":f(extra["arrival_se"],4),"ArrivalCI":"["+f(extra["arrival_ci"][0],4)+", "+f(extra["arrival_ci"][1],4)+"]",
      "RevisitN":num(extra["revisit"]["n"]),"RevisitMean":f(extra["revisit"]["r"]/extra["revisit"]["n"],4),
      "InitialMean":f(extra["initial"]["r"]/extra["initial"]["n"],4),
      "ShortREGap":f(max(abs(extra["short_re"][s]-float(re[s]["re"])) for s in range(24)),4),
      "SERatio":f(float(next(r["se"] for r in dep if r["method"]=="shared_franchise"))/float(next(r["se"] for r in dep if r["method"]=="game")),2),
      "REPlays":num(total["eligible"]),"REErrors":num(total["errors"]),
      "REExcluded":num(total["all"]-total["eligible"]),
      "REHalves":num(total["halves"]),"RERuns":num(total["runs"]),
      "REInitial":f(re[0]["re"],9),"MarkovInitial":f(re[0]["markov_re"],9),
      "REInitialRounded":f(re[0]["re"]),
      "EmptyNonbatterN":num(empty_nonbatter),
      "BatterMHratio":f(mh_num/mh_den),
      "BatterMHsupport":str(mh_support),
      "GameSEpp":pct(next(r["se"] for r in dep if r["method"]=="game"),5),
      "BlockSEpp":pct(next(r["se"] for r in dep if r["method"]=="schedule_block"),5),
      "REFirst":f(re[1]["re"]),"REOneOut":f(re[8]["re"]),
      "REFirstDelta":f(float(re[1]["re"])-float(re[0]["re"])),
      "REOutDelta":f(float(re[8]["re"])-float(re[0]["re"])),
      "REErrorValue":f(rv[1]["mean_re24"]),"REErrorRuns":f(rv[1]["mean_immediate_runs"]),
      "REFutureChange":f(float(rv[1]["mean_re24"])-float(rv[1]["mean_immediate_runs"])),
      "REGap":f(max(abs(float(r["re"])-float(r["markov_re"])) for r in re.values()),5),
      "REResidual":f(max(abs(float(r["empirical_bellman_residual"])) for r in re.values()),5),
      "FlowRETotal":f(total["runs"]-total["halves"]*float(re[0]["re"]),3),
      "ArrivalErrorMean":f(arr[1]["r"]/arr[1]["n"],4),
      "ArrivalNonerrorMean":f(arr[0]["r"]/arr[0]["n"],4),
      "ArrivalGap":f(arr[1]["r"]/arr[1]["n"]-arr[0]["r"]/arr[0]["n"],4),
      "CompositionPP":pct(d["composition"]),"WithinPP":pct(d["within_type"]),
      "DifferencePP":pct(d["difference"]),"MHratio":f(rm["mh_risk_ratio"]),
      "MHsupport":str(rm["mh_supported_strata"]),"MHmissing":str(rm["mh_unsupported_strata"]),
      "LeaveLow":pct(rm["leave_franchise_out_range"][0]),"LeaveHigh":pct(rm["leave_franchise_out_range"][1]),
    }
    emit("macros.tex","\n".join(rf"\newcommand{{\{k}}}{{{v}}}" for k,v in macros.items())+"\n")
    emit("contact.tex",table("lrrrr",["Outs","Empty N","Occupied N",r"Empty (\%)",r"Occupied (\%)"],
      ([o,num(occ[o,"empty"]["plays"]),num(occ[o,"occupied"]["plays"]),pct(occ[o,"empty"]["risk"]),pct(occ[o,"occupied"]["risk"])] for o in range(3))))
    emit("decomposition.tex",table("lrrr",["Population","Difference (pp)","Composition (pp)","Within type (pp)"],
         ([label,*[pct(x) for x in extra[k]]] for label,k in (("Batter events","batter"),("Contact events","contact")))))
    emit("type-counts.tex",table("lrrrrrr",["Type","Empty N","Empty EP",r"Risk (\%)","First N","First EP",r"Risk (\%)"],
         ([label,*[v for n,e in extra["counts"][k] for v in (num(n),num(e),pct(e/n))]]
          for label,k in (("Ground","ground"),("Airborne","air"),("Strikeout","strikeout"),("Other batter","other_batter"),("Non-batter","runner_only")))))
    emit("error-charges.tex",table("rr",["Errors on event","Events"],([k,num(v)] for k,v in sorted(extra["charges"].items()))))
    names={"game":"Game","schedule_block":"Schedule block","shared_franchise":"Shared franchise"}
    emit("dependence.tex",table("lrrr",["Covariance","Groups","Difference (pp)",r"95\% interval (pp)"],
       ([names[r["method"]],num(r["clusters"]),pct(r["difference"],4),
          "["+pct(r["ci_low"],4)+", "+pct(r["ci_high"],4)+"]"] for r in dep)))
    emit("re.tex",table("lrrr",["Occupied bases","0 outs","1 out","2 outs"],
       ([BASES[b],*[f(re[8*o+b]["re"]) for o in range(3)]] for b in range(8))))
    emit("re-reference.tex",table("llrrrr",["Runners","Outs","Visits",r"$R(s)$",r"$M(s)$",r"$M(s)-R(s)$"],
       ([BASES[b],o,num(re[8*o+b]["plays"]),f(re[8*o+b]["re"],4),f(re[8*o+b]["markov_re"],4),
          f(float(re[8*o+b]["markov_re"])-float(re[8*o+b]["re"]),5)] for b in range(8) for o in range(3))))
    emit("markov-gap.tex",table("lrrr",["Occupied bases","0 outs","1 out","2 outs"],
       ([BASES[b],*[f(float(re[8*o+b]["markov_re"])-float(re[8*o+b]["re"]),5) for o in range(3)]] for b in range(8))))
    emit("re-values.tex",table("lrrrr",["Label","Plays","Runs","Mean runs","Mean RE24"],
       ([("Error" if e else "Non-error"),num(rv[e]["plays"]),num(rv[e]["runs"]),f(rv[e]["mean_immediate_runs"],4),f(rv[e]["mean_re24"],4)] for e in (0,1))))
    emit("arrivals.tex",table("lrrrr",["Season","Error N","Mean future runs","Non-error N","Mean future runs"],
        ([label,num(a[1]["n"]),f(a[1]["r"]/a[1]["n"],4),num(a[0]["n"]),f(a[0]["r"]/a[0]["n"],4)] for label,a in [(y,audits[y][1]) for y in years]+[("Pooled",arr)])))
    heat=[r"\begin{tikzpicture}[x=1.6cm,y=.76cm,font=\small]"]
    mx=max(float(r["re"]) for r in re.values())
    for o in range(3):
        head="1 out" if o==1 else f"{o} outs"
        heat.append(rf"\node[font=\bfseries] at ({o},.95) {{{head}}};")
    for b in range(8):
        heat.append(rf"\node[anchor=east] at (-.9,{-b}) {{{BASES[b]}}};")
        for o in range(3):
            v=float(re[8*o+b]["re"]);shade=round(6+53*v/mx)
            heat.append(rf"\node[draw=white,fill=teal!{shade}!white,minimum width=1.6cm,minimum height=.76cm] at ({o},{-b}) {{{v:.3f}}};")
    emit("re-heatmap.tex","\n".join(heat+[r"\end{tikzpicture}"])+"\n")
    contact=[r"\begin{tikzpicture}",
        r"\begin{axis}[width=.9\linewidth,height=6cm,ybar,bar width=16pt,ymin=0,xtick={0,1,2},xticklabels={0 outs,1 out,2 outs},ylabel={Error plays (\%)},legend style={at={(.5,1.02)},anchor=south,legend columns=2}]"]
    for name,color,label in (("empty","blue!65","Bases empty"),("occupied","orange!80","Any runner")):
        coords=" ".join(f"({o},{100*float(occ[o,name]['risk']):.8f})" for o in range(3))
        contact.extend([rf"\addplot[fill={color},draw={color}] coordinates {{{coords}}};",
                        rf"\addlegendentry{{{label}}}"])
    emit("contact-plot.tex","\n".join(contact+[r"\end{axis}\end{tikzpicture}"])+"\n")
    dependence=[r"\begin{tikzpicture}",
      r"\begin{axis}[width=.70\linewidth,height=5.6cm,xtick distance=0.05,ymin=-.5,ymax=2.5,ytick={0,1,2},yticklabels={Game,Schedule block,Shared franchise},xlabel={Risk difference (percentage points)},grid=major]"]
    for i,r in enumerate(dep):
        x=100*float(r["difference"]);err=100*float(r["se"])*1.96
        dependence.append(rf"\addplot[only marks,mark=*,blue!70!black,error bars/.cd,x dir=both,x explicit] coordinates {{({x:.8f},{i}) +- ({err:.8f},0)}};")
    emit("dependence-plot.tex","\n".join(dependence+[r"\end{axis}\end{tikzpicture}"])+"\n")
    # Team comparison: actual BAL full-season and splits; rank from M2b.
    srows={(r["season"],r["club"],r["fielding_side"]):r for r in rows(m2/"database/summary.csv") if r["scope"]=="fielding_club"}
    spread=[]
    for y in years:
        clubs=[r for (year,c,side),r in srows.items() if year==y and side=="all"]
        require(len(clubs)==30,"Missing actual club rows")
        x=[float(r["error_play_rate"]) for r in clubs]
        z=[float(r["der"]) for r in clubs]
        xbar=sum(x)/len(x); zbar=sum(z)/len(z)
        corr=sum((a-xbar)*(b-zbar) for a,b in zip(x,z))/math.sqrt(
            sum((a-xbar)**2 for a in x)*sum((b-zbar)**2 for b in z))
        spread.append([y,pct(min(x)),pct(max(x)),f(corr)])
    emit("club-spread.tex",table("lrrr",["Season",r"Minimum risk (\%)",r"Maximum risk (\%)","Pearson correlation"],spread))
    ranks={(r["season"],r["club"],r["metric"]):r for r in rows(m2/"database/rankings.csv")}
    emit("baltimore.tex",table("lrrrrrr",["Year","Home E","Away E","Total E",r"Risk (\%)","DER","DER rank"],
      ([y,srows[y,"BAL","home"]["errors"],srows[y,"BAL","visitor"]["errors"],srows[y,"BAL","all"]["errors"],
        pct(srows[y,"BAL","all"]["error_play_rate"]),f(srows[y,"BAL","all"]["der"],4),ranks[y,"BAL","der"]["rank"]] for y in years)))
    emit("rank-leaders.tex",table("llll",["Year","Fewest errors","Lowest event risk","Highest DER"],
      ([y,*[", ".join(sorted(k[1] for k,v in ranks.items() if k[0]==y and k[2]==metric and v["rank"]=="1"))
             for metric in ("errors","error_play_rate","der")]] for y in years)))
    emit("trace.tex",table("rrrllrr",["Event","Inning","Bat","Before","After","Runs","E"],
       ([r["event"],r["inning"],r["bat"],state(r["s"]),state(r["t"]),r["runs"],r["errors"]] for r in trace)))
    navigation=[]
    catalog=[]
    for y in years:
        clubs=sorted(k[1] for k in srows if k[0]==y and k[2]=="all")
        require(len(clubs)==30,"Incomplete team navigation")
        navigation.append(rf"\subsection*{{{y}}}")
        navigation.append(r"\begin{center}")
        navigation.append(table("llllll",["","","","","",""],
            ([rf"\hyperlink{{team-{y}-{c}}}{{{c}}}" for c in clubs[i:i+6]]
             for i in range(0,30,6))))
        navigation.append(r"\end{center}")
        for c in clubs:
            require((out/"teams"/f"{y}-{c}.tex").exists(),"Missing team fragment")
            catalog.extend([rf"\hypertarget{{team-{y}-{c}}}{{}}",
                            rf"\input{{generated/teams/{y}-{c}.tex}}"])
    emit("navigation.tex","\n".join(navigation)+"\n")
    emit("catalog.tex","\n".join(catalog)+"\n")
    # Preserve M3 as its own standalone source; create a book-specific copy
    # with the extended discussion inserted before the scoring section.
    body=(Path(__file__).parent/"statistics-body.tex").read_text(encoding="utf-8")
    marker=r"\section{Scoring on error plays}"
    require(body.count(marker)==1,"M3 section marker changed")
    body=body.replace(r"\chapter{The mathematics of fielding errors}",r"\chapter{The mathematical statistics of fielding errors}")
    start=body.index("The defensive efficiency ratio (DER) used here is")
    stop=body.index(r"\section{The base-out state space}",start)
    body=body[:start]+r"The operational DER is defined in Section~\ref{sec:der}."+"\n\n"+body[stop:]
    body=body.replace("in these seasons.", "in these seasons, calculated before rounding (the rounded table can differ slightly).")
    body=body.replace(marker,r"\input{chapters/robustness.tex}"+"\n"+marker)
    body=body.replace("The original Uniformity Hypothesis concerns exposure: empty bases occur\nmore than twice as often as a lone runner on first, pooling all out\ncounts.",r"""The original Uniformity Hypothesis concerns exposure. It states that
\begin{equation}\label{eq:uniformity}
 \frac{\sum_{o=0}^2 N_{(o,0,0,0)}}{\sum_{o=0}^2 N_{(o,1,0,0)}}>2.
\end{equation}
This is a frequency statement, not a statement about conditional risk.""")
    body=body.replace(r"\texttt{publication/generate.py} reconstruct all numerical tables and",r"\path{robustness_stats.py} and the publication generators reconstruct the numerical tables and")
    body=body.replace(r"\texttt{comparative\_stats.py}, and",r"\path{comparative_stats.py},")
    body=body.replace(r"\texttt{export\_errors.py},",r"\path{export_errors.py},")
    body=body.replace(r"\texttt{season\_stats.py},",r"\path{season_stats.py},")
    notice=body.find(r"\medskip"+"\n"+r"\noindent The information used here")
    if notice>=0:
        body=body[:notice]
    emit("statistics.tex",body)
    info={"m2_database_sha256":sha(m2/"database/manifest.json"),
          "m2_comparisons_sha256":sha(m2/"comparisons/manifest.json"),
          "m4_robustness_sha256":sha(robust/"manifest.json"),
          "audit":dict(total),"arrival":{str(k):dict(v) for k,v in arr.items()},
          "logging_diagnostic":{"empty_nonbatter_foul_errors":empty_nonbatter,"batter_mh_ratio":mh_num/mh_den,"supported_strata":mh_support},
          "club_spread_display":spread,
          "referee_diagnostics":extra,
          "output_sha256":{p.name:sha(p) for p in sorted(book.glob("*.tex"))}}
    (book/"manifest.json").write_text(json.dumps(info,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(info,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("m2","m4","output"):
        p.add_argument(arg,type=Path)
    a=p.parse_args()
    build(a.m2,a.m4,a.output)
