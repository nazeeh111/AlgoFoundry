"""Check hidden-depth search histories from archived geometry and proofs.

No design solver is imported. Use a determinant of the inactive block,
enumerate loss breakpoints, replay both policies, and verify each final
integer formula against the archived exclusion of the preceding depth.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from math import factorial,isfinite
from pathlib import Path
import json
import runpy

p=runpy.run_path(str(Path(__file__).with_name("correction.py")))
check,read,dot=(p[k] for k in ("check","read","dot"))
helper=p["marginal"]
METHODS=("ascending","volume","initial","learned")


def volume(doc,H,w):
    a=[H[i] for i in doc["inactive"]]
    v=F(1,factorial(len(a)))/abs(p["polynomial"]["determinant"](a))
    slack=F(doc["real"])*F(doc["spec"]["tolerance"])
    x=list(map(F,doc["row"]))
    for c in zip(*helper["old"]["inverse"](a)):
        q=[dot(h,c) for h in H]
        v*=sum(helper["old"]["ray"](x,[s*t for t in q],w,slack) for s in (1,-1))
    d=0
    while d<80 and (1<<(len(a)*d))*v<1:
        d+=1
    check(v>0,"invalid volume")
    return v,d


def check_steps(run,depth,guess,attempted,ascending):
    log=run["history"]
    success=bool(attempted and attempted[-1]["success"])
    if ascending:
        expected=list(range(depth+1))
    elif guess<depth:
        check(not success,"impossible policy success")
        expected=list(range(guess,depth+1))
    else:
        expected=list(range(guess-int(success),max(depth-2,-1),-1))
    check(len(log)==len(expected),"search length")
    previous=Counter()
    fields={"continuous","pivots","fixed_children","integer_witnesses","branches"}
    check(set(run["work"])==fields,"unknown price metric")
    for s,k in zip(log,expected,strict=True):
        if not ascending:
            check(s["bits"]==k and s["found"]==(k>=depth),"incorrect feasible-depth trace")
        check(all(type(s[q]) is int and s[q]>=previous[q] for q in fields),"invalid counter")
        check(s["integer_witnesses"]==previous["integer_witnesses"]+int(k>=depth),
              "unaccounted exact witness")
        previous=s
    check(all(run["work"][q]==previous[q] for q in fields) and
          run["work"]["continuous"]<=20000,"unbilled decision")


def audit(root):
    records=read(root/"unknown-precision.json")
    docs=read(root/"correction/references.json")
    times={k:read(root/"unknown-time"/(k+".json")) for k in ("shared","separate")}
    actor=read(Path("model/correction.json"))
    init={"branch":[int(i==9) for i in range(19)],"priority":[int(i==9) for i in range(27)]}
    check(len(records)==len({r["key"] for r in records})==639,"wrong input population")
    count={k:Counter() for k in METHODS}
    offsets=Counter()
    joint=Counter()
    for i,(r,z) in enumerate(zip(records,docs,strict=True)):
        doc=z["proof"]
        b=doc["bits"]
        check(z["key"]==r["key"] and set(r["results"])==set(METHODS),"input order or comparison set")
        for table in times.values():
            d=table[i]
            check(d["key"]==z["key"] and set(d["values"])==set(METHODS)|{"geometry"},"timing keys")
            check(all(set(a)=={"cpu","wall"} and all(isfinite(t) and t>=0 for t in a.values())
                      for a in d["values"].values()),"invalid timing")
        n,world=p["task_proof"](doc)
        origin,H,w,M,target=world[:5]
        v,d=volume(doc,H,w)
        offsets[d-b]+=1
        probe=dict(doc,bits=d)
        basis=world if d==b else helper["start"](probe,(M,target,origin,list(zip(*H))))
        case=p["Replay"](probe,world=basis)
        for label,run in r["results"].items():
            check(run["status"]=="success" and run["depth"]==b and run["nodes_below"]==n,
                  "reference precision")
            x=run["x"]
            check(len(x)==len(w) and all(type(t) is int for t in x) and
                  [dot(h,x) for h in M]==[k*(1<<b) for k in target] and
                  dot(w,map(abs,x))<=(1<<b)*F(doc["real"])*(1+F(doc["spec"]["tolerance"])),
                  "invalid integer formula")
            attempts=[]
            if label!="ascending":
                check(run["guess"]==d and F(run["volume"])==v,"wrong volume forecast")
                policies={"initial":init,"learned":actor}
                paths=case.run(policies[label]) if label in policies else ()
                for path in paths:
                    trial=case.trial(path)
                    attempts.append(dict(cost=trial["cost"],coords=trial["coords"],path=list(path),
                        success=trial["rank"] is None,excess=str(trial["loss"])))
                check(attempts==run["attempts"] and run["nodes"]==len({
                      path[:j] for path in paths for j in range(case.h)}),"different proposal history")
                own=bool(attempts and attempts[-1]["success"] and b==d)
                check(run["from_policy"]==own and
                      (not own or case.trial(paths[-1])["row"]==x),"incorrect attribution")
            check_steps(run,b,d,attempts,label=="ascending")
            count[label].update(run["work"])
            count[label].update(trials=len(attempts),prefixes=run.get("nodes",0),
                optimal=int(run.get("from_policy",False)),proofs=1,lower_nodes=n)
        pair=tuple(int(r["results"][label]["from_policy"]) for label in ("initial","learned"))
        joint["".join(map(str,pair))]+=1
        if (i+1)%100==0:
            print(i+1,"unknown precision problems checked",flush=True)
    return dict(inputs=len(records),methods={k:dict(v) for k,v in count.items()},guesses=sorted(offsets.items()),
                attribution=dict(joint),clocks={key:{method:{a:sum(x["values"][method][a] for x in tab)
                   for a in ("cpu","wall")} for method in ("geometry",*METHODS)} for key,tab in times.items()})


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path("results"))
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    summary=audit(args.root)
    print(summary,flush=True)
    with args.out.open("x") as out:
        out.write(json.dumps(summary,sort_keys=True,separators=(",",":"))+"\n")
