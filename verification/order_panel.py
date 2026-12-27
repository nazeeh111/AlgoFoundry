"""Rebuild every pricing decision, all paired outcomes, and all comparator fits.

Imports are confined to the independent readers. Never call a policy.
The only cache is for the truth-independent lower-bound minimizer for
a given set of observed failures, shared inside this checker.
"""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from random import Random
import runpy
import numpy as np

q=runpy.run_path(str(Path(__file__).with_name("trial_queries.py")))
p=q["p"]
v=p["v"]
check,read,raw,digest=(p[f] for f in ("check","read","raw","token"))


def logistic(r,labels):
    X=np.array(r,dtype=np.float64)/10000
    y=np.array(labels,dtype=np.float64)
    theta=np.zeros(16)
    # Iteratively reweighted ridge regression, with the same fixed penalty.
    for _ in range(12):
        z=(X*theta).sum(1)
        prob=1/(1+np.exp(-z.clip(-30,30)))
        w=prob*(1-prob)
        rhs=X.T@(w*z+y-prob)
        theta=np.linalg.solve(np.eye(16)+(w*X.T)@X,rhs)
    return [int(k) for k in np.rint(1e6*theta)]


def paid(history,rows,doc):
    check(doc["traces"]==digest(rows) and doc["source"]==digest(history) and
          doc["unit"]==10000 and doc["features"]==q["names"],"predictor source")
    x=[q["compute"](row) for row in rows]
    seen=[]
    for report,trained in zip(history["stages"],doc["stages"],strict=True):
        seen.extend(b for call in report["trace"] for b in call["asks"])
        obs=[x[i][j] for i,j,_ in seen]
        truth=[k for _,_,k in seen]
        w=logistic(obs,truth)
        check(dict(failures=sum(truth),weights=w,tasks=report["n"],labels=len(obs),
                   source=digest(seen))==trained,"earlier logistic control")
    check(len(seen)==5292,"purchase count")
    Random(4510692).shuffle(truth)
    check(doc["shuffled"]==logistic(obs,truth),"shuffled predictor")


def predictive(rows,labels,doc):
    flags=[[i,j,int(h)] for i,y in enumerate(labels) for j,h in enumerate(y)]
    data=[x for row in rows for x in q["compute"](row)]
    y=[t[-1] for t in flags]
    check(doc==dict(weights=logistic(data,y),failures=sum(y),labels=len(y),
                    source=digest(rows),answers=digest(flags)),"fully priced predictor")


def air(folder,cert):
    result=[]
    for k,group in sorted(cert["groups"].items()):
        record=read(folder/(k+".json"))
        check(digest(record)==group["digest"],"air certificate mismatch")
        rows=record["traces"]
        flags=[]
        for trace,cal in zip(rows,record["calibration"],strict=True):
            flags.append([cal["pay"][r]>cal["limit"] for r in trace["programs"]])
        result.append((k,rows,flags))
    return result


def source(root):
    rows,labels=p["inputs"](Path("results/centering"))
    ids=p["partition"](rows,"cost0",p["FAMILIES"])
    binding=read(root/"train.json")
    witness=read(root/"clock-check.json")
    check(binding["source"]==digest(rows) and binding["responses"]==digest(labels)
          and witness["source"]==digest(binding),"discovery fit or price mismatch")
    for a,b in zip(binding["stages"],witness["stages"],strict=True):
        check(a["weights"]==b["weights"],"direct weights")
    fitting=read(root/"fit.json")
    paid(read(Path("results/centering/models/conditional.json")),rows,fitting)
    control=read(root/"controls.json")
    predictive(rows,labels,control["history"])
    clock=read(root/"control-clocks.json")
    check(clock["source"]==digest(control) and read(root/"train-time.json")["check"]==digest(fitting),
          "predictive timings")
    for k in ("local","history"):
        p["validate_time"](clock[k])
    p["validate_time"](read(root/"train-time.json")["fit"])
    check(read(Path("model/trial-order.json"))==witness["stages"][-1]["weights"],"weight export")
    methods={"hash":"hash","batch":"hash","impact":"impact","shuffled":fitting["shuffled"],
             "full-predict":control["history"]["weights"],"local-predict":control["local"]["weights"]}
    for j in range(4):
        methods["direct-%d"%(j+1)]=witness["stages"][j]["weights"]
        methods["predict-%d"%(j+1)]=fitting["stages"][j]["weights"]
    methods["reverse"]=[-x for x in methods["direct-4"]]
    for j in range(1,16):
        for name,value in (("up",1),("down",-1)):
            w=[0]*16
            w[j]=value
            methods[f"{name}-{j:02}"]=w
    dataset=[(str(j),[rows[u] for u in g],[labels[u] for u in g]) for j,g in enumerate(ids)]
    return methods,dataset,control


def inspect(rows,labels,methods,seed,report):
    core=[dict(row,coords=list(range(len(f)))) for row,f in zip(rows,labels,strict=True)]
    facts={(i,j) for i,table in enumerate(labels) for j,bad in enumerate(table) if bad}
    known={}
    features=[r["features"] for r in core]
    design=[q["compute"](r) for r in rows]
    def solve(bad):
        if bad not in known:
            answers=[{} for _ in rows]
            for i,j in bad:
                answers[i][j]=True
            r=v["cheapest"](core,features,answers,"conditional")
            pairs=[v["choose"](row,z,r["weights"]) for row,z in zip(core,features,strict=True)]
            known[bad]=(r["floor"],r["weights"],pairs)
        return known[bad]
    optimum,guide,required=solve(frozenset(facts))
    check(report["loss"]==optimum and report["weights"]==guide and
          set(report["actors"])==set(methods),"wrong empirical target or actors")
    mandatory,pos=p["terminal"](core,guide,facts)
    check(len(mandatory)==optimum,"wrong objective")
    summary={}
    for actor,w in methods.items():
        active=set()
        told=set()
        history=[]
        simulations=0
        while True:
            floor,action,pairs=solve(frozenset(active))
            choices=[]
            for i,(a,b) in enumerate(pairs):
                test=(i,b if (i,a) in active else a)
                if test in told:
                    continue
                _,j=test
                x=design[i][j]
                tie=sha256((seed+"/tie/%d/%d"%test).encode()).hexdigest()
                if w=="impact":
                    simulations+=1
                    after,_,changed=solve(frozenset(active|{test}))
                    displacement=sum(c!=d for c,d in zip(pairs,changed,strict=True))
                    priority=(floor-after,-displacement,x[13])
                else:
                    priority=0 if w=="hash" else -sum(c*d for c,d in zip(w,x,strict=True))
                choices.append((priority,tie,test))
            if not choices:
                check(floor==optimum and action==guide,"unjustified stop")
                break
            for _,_,test in sorted(choices)[:len(core) if actor=="batch" else 1]:
                i,j=test
                history.append([i,j,int(test in facts)])
                told.add(test)
                if test in facts:
                    active.add(test)
        check(len(told)==len(history) and pos|mandatory<=told and
              report["actors"][actor]==dict(path=history,simulations=simulations),
              "incorrect or repeated experiment for "+actor)
        summary[actor]=dict(price=len(history),rejections=len(active),wasted_success=len(told-active-pos),
                            lookaheads=simulations)
    return dict(actors=summary,necessary_success=len(pos),loss=optimum,objective=guide)


def flip(differences):
    dist=Counter({0:1})
    for d in differences:
        after=Counter()
        for x,amount in dist.items():
            after[x+d]+=amount
            after[x-d]+=amount
        dist=after
    price=sum(differences)
    return dict(savings=price,favorable=sum(v>0 for v in differences),
                adverse=sum(v<0 for v in differences),n=len(differences),
                tail=sum(c for s,c in dist.items() if s>=price),denominator=2**len(differences))


def totals(episodes,methods):
    result={}
    for actor in methods:
        effect=[e["actors"][actor]["price"]-e["actors"]["direct-4"]["price"] for e in episodes]
        z=Counter()
        for e in episodes:
            z.update(e["actors"][actor])
        result[actor]=dict(z,paired=flip(effect),
                          triples=flip([sum(effect[j:j+3]) for j in range(0,len(effect),3)]))
    return result


def calendar(records):
    expected={}
    for k in range(8,50):
        for variable in ("pm25","dewpoint"):
            name=f"{2013+k//12}-{k%12+1:02}-{variable}"
            expected[name]=variable
    check([r[0] for r in records]==sorted(expected),"require all 84 ordered months and signals")
    groups=Counter()
    for name,rows,labels in records:
        g=expected[name]
        check(len(labels)==len(rows) and len(rows) in ((12,) if g=="pm25" else (6,7,8)),
              "missing station or response")
        groups[g]+=len(rows)
    check(groups=={"pm25":504,"dewpoint":274},"signal populations")


def passed(stats,other):
    check(set(stats)=={"pm25","dewpoint"} and other and
          all(g[name]["paired"]["n"]==42 for g in stats.values() for name in other),
          "incomplete comparison")
    return all((r:=stats[g][name]["paired"])["savings"]>0 and 20*r["tail"]<r["denominator"]
               for g in stats for name in other)


def run(root,part,experiments,timing,pilot,pilot_audit,inputs,audit,seed,out):
    if part=="study":
        lock=runpy.run_path(str(Path(__file__).resolve().parents[1]/"tools/air_lock.py"))
        lock["verify"](seed)
        check(root.resolve()==Path("results/experiment-order").resolve(),"frozen model folder")
    methods,records,control=source(root)
    if part=="source":
        methods.pop("local-predict")
        check(seed=="pilot","development seed")
    else:
        cal=read(pilot_audit)
        check(cal["part"]=="pilot","pilot input")
        items=air(pilot,cal)
        predictive([r for _,rows,_ in items for r in rows],
                   [r for _,_,labels in items for r in labels],control["local"])
        if part=="pilot":
            check(seed=="development","fixture seed")
            records=items
        else:
            gate=read(audit)
            check(gate["part"]=="study" and len(seed)==40,"study inputs")
            records=air(inputs,gate)
            calendar(records)
    manifest=dict(actors=methods,episodes=[z[0] for z in records],part=part,seed=seed,source=digest(records))
    clock=read(timing/"registry.json")
    p["validate_time"](clock["load"])
    check(read(experiments/"registry.json")==manifest and clock["check"]==digest(manifest),"registry")
    names={k+".json" for k in manifest["episodes"]}|{"registry.json"}
    for folder in (experiments,timing):
        check({f.name for f in folder.glob("*.json")}==names,"inventory")
    output={}
    groups=defaultdict(list)
    hashes=[]
    for k,rows,labels in records:
        data=read(experiments/(k+".json"))
        clock=read(timing/(k+".json"))
        check(data["episode"]==k and data["registry"]==digest(manifest) and
              clock["check"]==digest(data) and set(clock["actors"])==set(methods),"bad linkage")
        hashes.append(digest(data))
        result=inspect(rows,labels,methods,seed+"/"+k,data)
        output[k]=result
        for name,t in clock["actors"].items():
            p["validate_time"](t)
        name=rows[0]["key"].split("-")[0] if part=="source" else k.split("-")[-1]
        groups[name].append(result)
        if len(output)%8==0:
            print("validated",len(output),flush=True)
    comparisons={k:totals(g,methods) for k,g in groups.items()}
    full=totals(list(output.values()),methods)
    summary=dict(part=part,registry=digest(manifest),logs=digest(hashes),episodes=output,
                 by_group=comparisons,total=full)
    if part=="study":
        controls=["hash","batch","full-predict","predict-4","impact","up-09"]
        main=passed(comparisons,controls)
        prior=["direct-1","direct-2","direct-3"]
        summary["decisions"]=dict(primary=main,cumulative=main and passed(comparisons,prior),
                                    all_others=passed(comparisons,set(methods)-{"direct-4"}))
    print(part,{k:r["price"] for k,r in full.items()},summary.get("decisions"))
    with out.open("xb") as f:
        f.write(raw(summary))


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("part",choices=("source","pilot","study"))
    parser.add_argument("--root",type=Path,default=Path("results/experiment-order"))
    parser.add_argument("--seed",required=True)
    for arg in ("experiments","timing","pilot","pilot-audit","inputs","audit","out"):
        parser.add_argument("--"+arg,type=Path,required=arg in ("experiments","timing","out"))
    args=parser.parse_args()
    check(args.part=="source" or (args.pilot and args.pilot_audit),"pilot verification paths required")
    check(args.part!="study" or (args.inputs and args.audit),"test verification paths required")
    run(**vars(args))
