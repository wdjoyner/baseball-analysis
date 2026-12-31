#!/usr/bin/env python3
"""Generate book-ready LaTeX from the validated M2b/M2c tables."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import tempfile

BASES = ["Empty", "1st", "2nd", "1st+2nd", "3rd", "1st+3rd", "2nd+3rd", "Loaded"]
TESTS = [
    ("pooled_equal_24_state_error_rates", "Equal state risks"),
    ("equal_season_standardized_error_rates", "Equal standardized season risks"),
    ("equal_additive_state_contrasts_across_seasons", "Equal additive state contrasts"),
]
SIDES = ("home", "visitor")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verified(directory, required=()):
    m = json.loads((directory / "manifest.json").read_text())
    if not set(required)<=set(m["output_sha256"]):
        raise ValueError("Required file hashes are absent")
    for name, digest in m["output_sha256"].items():
        if not re.fullmatch(r"[a-z_]+\.csv", name) or sha(directory / name) != digest:
            raise ValueError(f"Input hash mismatch: {name}")
    return m


def read(directory, name, key):
    with (directory / name).open(newline="", encoding="utf-8") as f:
        result = {}
        for r in csv.DictReader(f):
            k = key(r)
            if k in result:
                raise ValueError(f"Duplicate row: {k}")
            result[k] = r
    return result


def state(r):
    return int(r["outs"]), sum(int(r[k]) << i for i,k in enumerate(
        ("on_first", "on_second", "on_third")))


def num(n):
    return f"{int(n):,}"


def f(x, digits=3):
    return "--" if x == "" else f"{float(x):.{digits}f}"


def pct(x, digits=3):
    return r"\textemdash{}" if x == "" else f"{100*float(x):.{digits}f}"


def pv(x):
    x = float(x)
    if not 0 < x <= 1:
        raise ValueError("Invalid or underflowed p-value")
    if x >= .001:
        return "$"+f"{x:.4f}"+"$"
    m,e = f"{x:.2e}".split("e")
    return "$"+rf"{m}\times 10^{{{int(e)}}}"+"$"


def ci(low,high):
    return f"[{pct(low)}, {pct(high)}]"


def table(spec, headings, rows):
    result = [rf"\begin{{tabular}}{{{spec}}}", r"\toprule",
              " & ".join(headings)+r"\\", r"\midrule"]
    result.extend(" & ".join(map(str,r))+r"\\" for r in rows)
    return "\n".join(result+[r"\bottomrule",r"\end{tabular}"])+"\n"


def check_close(a,b):
    if not math.isclose(float(a),float(b),rel_tol=1e-10,abs_tol=1e-12):
        raise ValueError(f"Inconsistent inputs: {a} != {b}")


def coordinates(rows, field, lo=None, hi=None):
    items=[]
    for r in rows:
        y=100*float(r[field])
        point=f"({int(r['season'])},{y:.8f})"
        if lo:
            low,high=100*float(r[lo]),100*float(r[hi])
            check_close(y-low,high-y)
            point+=f" +- (0,{high-y:.8f})"
        items.append(point)
    return " ".join(items)


def generate(database,comparisons,output):
    database,comparisons,output=map(Path,(database,comparisons,output))
    dm=verified(database,("summary.csv","states.csv","positions.csv","rankings.csv","league_statistics.csv"))
    cm=verified(comparisons,("state_rates.csv","empty_vs_first.csv","standardized_rates.csv",
                             "scoring_association.csv","primary_tests.csv","state_weights.csv"))
    years=[str(y) for y in cm["years"]]
    if not years or years!=sorted(set(years),key=int) or any(not re.fullmatch(r"\d{4}",y) for y in years):
        raise ValueError("Invalid season list")
    for ms in (dm["seasons"],cm["input_manifests"]):
        if [str(m["season"]) for m in ms]!=years:
            raise ValueError("M2b/M2c season mismatch")
    sm=read(database,"summary.csv",lambda r:(r["season"],r["scope"],r["club"],r["fielding_side"]))
    st=read(database,"states.csv",lambda r:(r["season"],r["scope"],r["club"],r["fielding_side"],*state(r)))
    pos=read(database,"positions.csv",lambda r:(r["season"],r["scope"],r["club"],r["fielding_side"],r["position"]))
    bs=read(comparisons,"state_rates.csv",lambda r:(r["season"],*state(r)))
    exp=read(comparisons,"empty_vs_first.csv",lambda r:r["season"])
    standard=read(comparisons,"standardized_rates.csv",lambda r:r["season"])
    scoring=read(comparisons,"scoring_association.csv",lambda r:r["season"])
    tests=read(comparisons,"primary_tests.csv",lambda r:r["hypothesis"])
    labels=years+["pooled"]
    if any(set(obj)!=set(labels) for obj in (exp,standard,scoring)):
        raise ValueError("Incomplete comparison seasons")
    if set(bs)!={(y,o,b) for y in labels for o in range(3) for b in range(8)}:
        raise ValueError("Incomplete 24-state data")
    if set(tests)!={k for k,_ in TESTS}:
        raise ValueError("Unexpected primary test family")
    league=[sm[y,"league","MLB","all"] for y in years]
    for y,r,mi,ci_ in zip(years,league,dm["seasons"],cm["input_manifests"]):
        if hashlib.sha256((json.dumps(mi,indent=2)+"\n").encode()).hexdigest()!=ci_["m2b_manifest_sha256"]:
            raise ValueError(f"M2b/M2c provenance mismatch: {y}")
        for k in ("games","plays","error_plays"):
            if int(r[k])!=int(mi[k]) or int(r[k])!=int(ci_[k]):
                raise ValueError(f"Manifest mismatch: {y} {k}")
        for o in range(3):
            for b in range(8):
                a,t=bs[y,o,b],st[y,"league","MLB","all",o,b]
                if any(int(a[k])!=int(t[k]) for k in ("plays","error_plays","pa")):
                    raise ValueError(f"State mismatch: {y} {o} {b}")
                check_close(a["rate"],int(a["error_plays"])/int(a["plays"]))
        check_close(standard[y]["crude"],r["error_play_rate"])
    for o in range(3):
        for b in range(8):
            a=bs["pooled",o,b]
            for k in ("plays","error_plays","pa","pa_error_plays"):
                if int(a[k])!=sum(int(bs[y,o,b][k]) for y in years):
                    raise ValueError("Pooled state count mismatch")
            check_close(a["rate"],int(a["error_plays"])/int(a["plays"]))
    if sum(int(r["games"]) for r in league)!=cm["games"] or sum(int(r["plays"]) for r in league)!=cm["plays"]:
        raise ValueError("Pooled totals mismatch")
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        dest=Path(tmp)/"generated"
        dest.mkdir()
        def emit(name,content):
            (dest/name).write_text("% Generated by publication/generate.py; do not edit.\n"+content,
                                   encoding="utf-8")
        macros={
            "StudyYears":years[0]+"--"+years[-1] if years==[str(x) for x in range(int(years[0]),int(years[-1])+1)] else ", ".join(years),
            "StudyGames":num(cm["games"]), "StudyPlays":num(cm["plays"]),
            "StudyErrorPlays":num(sum(int(r["error_plays"]) for r in league)),
            "StudyErrors":num(sum(int(r["errors"]) for r in league)),
            "ReferenceYear":years[0],
            "SeasonDF":str(len(years)-1),
            "InteractionDF":str(23*(len(years)-1)),
            "MaxStandardizationGap":pct(max(abs(float(standard[y]["crude"])-float(standard[y]["standardized"])) for y in years)),
            "CrudeErrorScore":pct(sum(int(r["scoring_error_plays"]) for r in league)/sum(int(r["error_plays"]) for r in league))+r"\%",
            "EmptyExposureShare":pct(sum(int(bs["pooled",o,0]["plays"]) for o in range(3))/cm["plays"],1)+r"\%",
            "MinStateErrors":num(min(int(bs[y,o,b]["error_plays"]) for y in years for o in range(3) for b in range(8))),
            "ExposureRatio":f(exp["pooled"]["exposure_ratio"]),
            "ExposureInterval":"["+f(exp["pooled"]["exposure_low"])+", "+f(exp["pooled"]["exposure_high"])+"]",
            "EmptyRisk":pct(exp["pooled"]["empty_rate"])+r"\%",
            "FirstRisk":pct(exp["pooled"]["first_rate"])+r"\%",
            "FirstRiskRatio":f(float(exp["pooled"]["first_rate"])/float(exp["pooled"]["empty_rate"]),2),
            "FirstRiskDifference":pct(exp["pooled"]["first_minus_empty"]),
            "FirstRiskInterval":ci(exp["pooled"]["difference_low"],exp["pooled"]["difference_high"]),
            "StateP":pv(tests[TESTS[0][0]]["holm_p"]),
            "SeasonP":pv(tests[TESTS[1][0]]["holm_p"]),
            "ContrastP":pv(tests[TESTS[2][0]]["holm_p"]),
            "BatterP":pv(cm["pa_only_sensitivity"]["p"]),
            "ErrorScore":pct(scoring["pooled"]["standardized_error_scoring_probability"])+r"\%",
            "NonerrorScore":pct(scoring["pooled"]["standardized_nonerror_scoring_probability"])+r"\%",
            "ScoreDifference":pct(scoring["pooled"]["difference"]),
            "ScoreInterval":ci(scoring["pooled"]["ci_low"],scoring["pooled"]["ci_high"]),
        }
        for name,key in (("StateConclusion",TESTS[0][0]),("SeasonConclusion",TESTS[1][0]),("ContrastConclusion",TESTS[2][0])):
            macros[name]="rejected" if float(tests[key]["holm_p"])<.05 else "not rejected"
        macros["ExposureConclusion"]=("supported in each observed season" if all(float(exp[y]["exposure_ratio"])>2 for y in years)
                                       else "not supported in every observed season")
        emit("macros.tex","\n".join(rf"\newcommand{{\{k}}}{{{v}}}" for k,v in macros.items())+"\n")
        emit("league.tex",table("lrrrrrr",["Year","Games","Plays","Error plays","Errors","Runs on E","DER"],
            ([y,*[num(r[k]) for k in ("games","plays","error_plays","errors","runs_on_error_plays")],f(r["der"],4)]
             for y,r in zip(years,league))))
        emit("exposure.tex",table("lrrrr",["Year","Exposure ratio",r"Empty (\%)",r"First (\%)","Difference (pp)"],
            ([y.title(),f(exp[y]["exposure_ratio"]),pct(exp[y]["empty_rate"]),pct(exp[y]["first_rate"]),
              pct(exp[y]["first_minus_empty"])] for y in labels)))
        emit("tests.tex",table("lrrrr",["Null hypothesis",r"$W$","df",r"$p$",r"Holm $p$"],
            ([label,f(tests[k]["wald_chisq"],2),tests[k]["df"],pv(tests[k]["p"]),pv(tests[k]["holm_p"])]
             for k,label in TESTS)))
        emit("states.tex",table("llrrrr",["Runners","Outs","Plays","Error plays",r"Risk (\%)",r"95\% CI (\%)"],
            ([BASES[b],o,num(bs["pooled",o,b]["plays"]),num(bs["pooled",o,b]["error_plays"]),
              pct(bs["pooled",o,b]["rate"]),ci(bs["pooled",o,b]["ci_low"],bs["pooled",o,b]["ci_high"])]
             for b in range(8) for o in range(3))))
        emit("standardized.tex",table("lrrr",["Year",r"Crude (\%)",r"Standardized (\%)",r"95\% CI (\%)"],
            ([y,pct(standard[y]["crude"]),pct(standard[y]["standardized"]),
              ci(standard[y]["standardized_low"],standard[y]["standardized_high"])] for y in years)))
        emit("scoring.tex",table("lrrrr",["Year",r"Error (\%)",r"No error (\%)","Difference (pp)",r"95\% CI (pp)"],
            ([y.title(),pct(scoring[y]["standardized_error_scoring_probability"]),
              pct(scoring[y]["standardized_nonerror_scoring_probability"]),pct(scoring[y]["difference"]),
              ci(scoring[y]["ci_low"],scoring[y]["ci_high"])] for y in labels)))
        axis=r"\begin{axis}[width=.92\linewidth,height=5.7cm,xtick={"+",".join(years)+r"},xticklabel style={/pgf/number format/1000 sep=},xlabel={Season},ylabel={Error plays (\%)},legend style={at={(.5,1.02)},anchor=south,legend columns=2}]"
        end=r"\end{axis}\end{tikzpicture}"+"\n"
        a=[exp[y] for y in years]
        emit("risk-trends.tex",r"\begin{tikzpicture}"+axis+"\n"+
             r"\addplot[blue!70!black,thick,mark=*,error bars/.cd,y dir=both,y explicit] coordinates {"+coordinates(a,"empty_rate","empty_low","empty_high")+"};\n"+
             r"\addlegendentry{Bases empty}"+"\n"+
             r"\addplot[orange!85!black,thick,mark=square*,error bars/.cd,y dir=both,y explicit] coordinates {"+coordinates(a,"first_rate","first_low","first_high")+"};\n"+
             r"\addlegendentry{Lone runner on first}"+"\n"+end)
        a=[standard[y] for y in years]
        emit("standardized-trend.tex",r"\begin{tikzpicture}"+axis+"\n"+
             r"\addplot[gray,mark=triangle*,dashed] coordinates {"+coordinates(a,"crude")+"};\n"+
             r"\addlegendentry{Crude}"+"\n"+
             r"\addplot[blue!70!black,thick,mark=*,error bars/.cd,y dir=both,y explicit] coordinates {"+coordinates(a,"standardized","standardized_low","standardized_high")+"};\n"+
             r"\addlegendentry{Standardized}"+"\n"+end)
        heat=[r"\begin{tikzpicture}[x=1.45cm,y=.72cm,font=\small]",
              r"\node[anchor=east,font=\bfseries\small] at (-.8,.95) {Runners};"]
        maximum=max(float(bs["pooled",o,b]["rate"]) for o in range(3) for b in range(8))
        for o in range(3):
            heading=f"{o} out" if o==1 else f"{o} outs"
            heat.append(rf"\node[font=\bfseries\small] at ({o},.95) {{{heading}}};")
        for b,label in enumerate(BASES):
            heat.append(rf"\node[anchor=east] at (-.8,{-b}) {{{label}}};")
            for o in range(3):
                r=bs["pooled",o,b]
                shade=round(10+55*float(r["rate"])/maximum)
                heat.append(rf"\node[draw=white,fill=blue!{shade}!white,minimum width=1.45cm,minimum height=.72cm] at ({o},{-b}) {{{pct(r['rate'],2)}\%}};")
        emit("state-heatmap.tex","\n".join(heat+[r"\end{tikzpicture}"])+"\n")
        (dest/"teams").mkdir()
        index=[]
        all_teams=[]
        for y in years:
            clubs=sorted(k[2] for k in sm if k[:2]==(y,"fielding_club") and k[3]=="all")
            if len(clubs)!=30 or any(not re.fullmatch(r"[A-Z]{3}",c) for c in clubs):
                raise ValueError("Invalid club list")
            index.extend([rf"\section*{{{y}: actual fielding clubs}}",r"\begin{center}\small",
                table("lrrrrrr",["Club","Home E","Away E","Total E","Error plays",r"Risk (\%)","DER"],
                      ([c,*[sm[y,"fielding_club",c,s]["errors"] for s in ("home","visitor","all")],
                        sm[y,"fielding_club",c,"all"]["error_plays"],pct(sm[y,"fielding_club",c,"all"]["error_play_rate"]),
                        f(sm[y,"fielding_club",c,"all"]["der"],4)] for c in clubs)),
                r"\end{center}\clearpage"])
            for c in clubs:
                summary=[sm[y,"home_club",c,s] for s in SIDES]
                parts=[rf"\subsection*{{{c}, {y}: designated home games}}",
                    r"\noindent Home and visitor refer to the defending side; position totals count charged errors.",
                    r"\begin{center}\small",
                    r"\begin{minipage}[t]{.48\linewidth}\vspace{0pt}\centering",
                    table("lrr",["Measure","Home","Visitor"],
                         ([label,*[num(r[key]) for r in summary]] for key,label in
                          [("games","Games"),("plays","Plays"),("error_plays","Error plays"),("errors","Charged errors"),
                           ("runs_on_error_plays","Runs on error plays"),("scoring_error_plays","Scoring error plays")])),
                    r"\end{minipage}\hfill\begin{minipage}[t]{.48\linewidth}\vspace{0pt}\centering",
                    table("lrr",["Position","Home E","Visitor E"],
                         ([p,*[pos[y,"home_club",c,s,p]["errors"] for s in SIDES]] for p in
                          ("P","C","1B","2B","3B","SS","LF","CF","RF","unknown"))),
                    r"\end{minipage}\par\bigskip",
                    r"\textbf{Pre-play state counts and error-play rates}\par\smallskip",
                    table("llrrrrrr",["Runners","Outs","Home N","Home EP",r"Home \%","Vis. N","Vis. EP",r"Vis. \%"],
                         ([BASES[b],o,*[v for s in SIDES for v in (st[y,"home_club",c,s,o,b]["plays"],
                                st[y,"home_club",c,s,o,b]["error_plays"],
                                pct(st[y,"home_club",c,s,o,b]["error_probability_given_state"],2))]]
                          for b in range(8) for o in range(3))),
                    r"\par\smallskip\footnotesize N = plays; EP = error plays; \textemdash{} = no exposure.",
                    r"\end{center}\clearpage"]
                emit(f"teams/{y}-{c}.tex","\n".join(parts)+"\n")
                all_teams.append(rf"\input{{generated/teams/{y}-{c}.tex}}")
        emit("team-index.tex","\n".join(index))
        emit("all-team-tables.tex","\n".join(all_teams)+"\n")
        emit("team-sample.tex",r"\input{generated/teams/"+years[-1]+"-BAL.tex}"+"\n")
        info=dict(years=years,database_manifest_sha256=sha(database/"manifest.json"),
                  comparative_manifest_sha256=sha(comparisons/"manifest.json"),
                  team_fragments=30*len(years),
                  output_sha256={str(p.relative_to(dest)):sha(p) for p in sorted(dest.rglob("*.tex"))})
        (dest/"manifest.json").write_text(json.dumps(info,indent=2)+"\n")
        dest.rename(output)
    print(f"Generated {len(info['output_sha256'])} LaTeX fragments for {', '.join(years)}")
    return info


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("database","comparisons","output"):
        p.add_argument(name,type=Path)
    args=p.parse_args()
    generate(args.database,args.comparisons,args.output)
