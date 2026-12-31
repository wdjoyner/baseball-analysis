"""Draft 3 descriptive diagnostics; consumes the existing verified artifacts."""
from collections import Counter, defaultdict
import math

def diagnostics(m2,m4,years,cells,rows,sha,require,rm):
    types=("ground","air","strikeout","other_batter","runner_only")
    require(sum(cells["pooled",s,"contact_unknown"][0] for s in range(24))==0,
            "Unknown contact is nonempty; review manuscript")
    counts={k:[tuple(map(sum,zip(*(cells["pooled",8*o+b,k] for o in range(3)))))
               for b in (0,1)] for k in types}
    totals=[sum(counts[k][i][0] for k in types) for i in (0,1)]
    split=[sum(counts[k][1][1]/totals[1]-counts[k][0][1]/totals[0] for k in group)
           for group in (("runner_only",),types[:-1])]
    def decomposition(group):
        n,m=(sum(counts[k][i][0] for k in group) for i in (0,1))
        composition=within=0.
        for k in group:
            (a,e),(b,h)=counts[k]
            w,v=a/n,b/m
            p,q=e/a,h/b
            composition+=(v-w)*(p+q)/2
            within+=(v+w)*(q-p)/2
        delta=sum(counts[k][1][1] for k in group)/m-sum(counts[k][0][1] for k in group)/n
        require(math.isclose(delta,composition+within,abs_tol=1e-12),"Decomposition mismatch")
        return (delta,composition,within)
    batter=decomposition(types[:-1])
    contact=decomposition(types[:2])
    arrivals=defaultdict(lambda:[0,0,0,0])
    initial=Counter(); revisit=Counter(); short=defaultdict(Counter)
    interference=Counter(); charges=Counter()
    for item in rm["inputs"]:
        y=str(item["season"])
        path=m4/"robustness-input"/y/"events.csv"
        require(sha(path)==item["events_sha256"],"Event hash mismatch")
        ledger={(r["game_id"],r["event_id"]):r["event"]
                for r in rows(m2/"results"/y/"error_plays.csv")}
        last=None; key=None
        for r in rows(path):
            gid=r["game"]; s=int(r["s"]); n=int(r["errors"])
            if n:
                charges[n]+=1
                raw=ledger[gid,r["event"]]
                if raw.split(".")[0].split("/")[0]=="C":
                    interference["all"]+=1
                    if s%8 in (0,1): interference[s%8]+=1
            if r["re_eligible"]!="1":
                continue
            k=(gid,r["inning"],r["bat"])
            future=int(r["runs"])+int(r["later"])
            if int(r["inning"])<=8:
                short[s]["n"]+=1;short[s]["r"]+=future
            if s==0:
                a=initial if k!=key else revisit
                a["n"]+=1;a["r"]+=future
            if k==key and last["s"]=="0" and last["t"]=="1" and s==1:
                e=int(int(last["errors"])>0)
                v=arrivals[gid]; v[2*e]+=1;v[2*e+1]+=future
                if e and ledger[gid,last["event"]].split(".")[0].split("/")[0]=="C":
                    interference["arrival"]+=1
            last=r;key=k
    n0,r0,n1,r1=map(sum,zip(*arrivals.values()))
    p,q=r0/n0,r1/n1
    # All games are clusters, including those with no qualifying arrival.
    g=rm["games"]
    u=[(v[3]-q*v[2])/n1-(v[1]-p*v[0])/n0 for v in arrivals.values()]
    se=math.sqrt(g/(g-1)*sum(x*x for x in u))
    risks=[(sum(counts[k][i][1] for k in types)-interference[i])/
           (totals[i]-interference[i]) for i in (0,1)]
    require(sum(charges.values())==rm["error_plays"],"Error charge count mismatch")
    return dict(counts=counts,split=split,batter=batter,contact=contact,
                interference=dict(interference),charges=dict(charges),
                no_interference_difference=risks[1]-risks[0],no_interference_ratio=risks[1]/risks[0],
                arrival_se=se,arrival_ci=[q-p-1.96*se,q-p+1.96*se],
                initial=dict(initial),revisit=dict(revisit),
                short_re=[short[s]["r"]/short[s]["n"] for s in range(24)])
