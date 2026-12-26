"""Isolate the effect of supplying terminal labels after choosing contexts.

The first phase replays one frozen list of path names without any price.
The second phase chooses balanced paths independently of all training
histories. Evaluation on exposed observations is a diagnostic only.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from algofoundry.convex import require
from algofoundry.screen import Gate,measure,canonical,secants
from algofoundry.unpriced import table,unpriced_gate,unpriced_blend
from algofoundry.train_correction import clock,duration,prepare,read,save,split


def inputs():
    records=read("results/correction-inputs.json")
    split(records)  # Reject unexpected fields, multiplicities or extra cases.
    return {r["key"]:prepare(r) for r in records}


def strip():
    steps=[]
    for j in range(1,6):
        training=read(f"results/correction/fits/continuous/stage-{j}.json")
        steps.append([(name,item["path"]) for update in training["updates"]
                      for name,rows in update["new"].items() for item in rows])
    return steps


def digest(text):
    return sha256(text.encode()).digest()


def balanced(data):
    """Three paths per input, plus a fourth on 243 inputs."""
    grant=set(sorted(data,key=lambda k:digest("extra/"+k))[:243])
    picks=[]
    for key,t in data.items():
        candidates=[format(j,f"0{t.h}b") for j in range(1<<t.h)]
        number=3+int(key in grant)
        cases=sorted(candidates,key=lambda p:digest("choice/"+key+"/"+p))[:number]
        picks.extend((key,p) for p in cases)
    require(len(set(picks))==2160,"sample count")
    return picks


def collect(tasks,indices):
    seen=set()
    observations=[]
    for k,p in indices:
        require((k,p) not in seen,"repeated path")
        seen.add((k,p))
        observations.append(measure(tasks[k],tuple(map(int,p))))
    require(not any(t.submissions or t.log or t.feedback for t in tasks.values()),
            "price or feedback consulted")
    return observations


def fit(sample):
    entries=table(sample)
    bank={}
    result={}
    for width in (1,2,3):
        rule,n=unpriced_gate(entries,width)
        key=f"k{width}"
        bank[key]=rule
        result[key]=dict(weights=rule.export(),unresolved=n)
    pair,info=unpriced_blend(sample)
    result["mixture"]=dict(weights=pair.export(),unresolved=info["unresolved"],ambiguous=info["ambiguous"])
    bank["mixture"]=pair
    return bank,result


def apply(gate,sample):
    decisions=[gate.evaluate(x) for x in sample]
    return dict(queries=sum(y is None for y,n in decisions),readouts=sum(n for y,n in decisions),
                accepts=sum(y is True for y,n in decisions),rejects=sum(y is False for y,n in decisions))


def independent(out):
    """No training trajectories, model files, or terminal answers required."""
    tasks=inputs()
    probes=balanced(tasks)
    models,summary=fit(collect(tasks,probes))
    out.mkdir(parents=True,exist_ok=False)
    save(out/"balanced.json",dict(inputs=probes,fits=summary))
    save(out/"screen.json",models["k2"].export())
    print(len(tasks),"inputs",len(probes),"vectors",sum(t.submissions for t in tasks.values()),
          "disclosed prices",flush=True)


def run(schedule,out,timing):
    out.mkdir(parents=True,exist_ok=False)
    t0=clock()
    tasks=inputs()
    cost=dict(setup=duration(t0))
    selections=read(schedule)
    require(len(selections)==5,"missing stage")
    history=[]
    records=[]
    for i,stage in enumerate(selections,1):
        mark=clock()
        history.extend(collect(tasks,stage))
        policies,fitted=fit(history)
        cost[f"replay-{i}"]=duration(mark)
        records.append(dict(samples=len(history),fits=fitted))
        print("observations",i,len(history),[v["unresolved"] for v in fitted.values()],flush=True)
    save(out/"without-prices.json",records)
    start=clock()
    schedule=balanced(tasks)
    other=collect(tasks,schedule)
    generic,results=fit(other)
    cost["uniform"]=duration(start)
    save(out/"balanced.json",dict(inputs=schedule,fits=results))
    # Cross-evaluation starts only after fitting both sets of bounds.
    controls=dict(envelope=Gate(canonical()),secants=Gate(secants()))
    report={"replay":{},"uniform":{}}
    for label,contexts in (("replay",history),("uniform",other)):
        for group,models in (("replay",policies),("uniform",generic),("fixed",controls)):
            report[label][group]={name:apply(model,contexts) for name,model in models.items()}
    save(out/"cross.json",report)
    # The old weights are opened here solely for the comparison.
    recovery=[]
    for j,stage in enumerate(records,1):
        v=stage["fits"]
        target=read(f"results/blend/stage-{j}.json")
        prior=target["model"]
        check={f"k{k}":list(map(list,v[f"k{k}"]["weights"]["coefficients"]))==
                 read(f"results/screen/fits/stage-{j}-k{k}.json")["model"]["coefficients"] for k in (1,2,3)}
        pair=v["mixture"]
        require(list(map(list,pair["weights"]["weights"]))==prior["weights"]
            and list(map(list,pair["weights"]["coefficients"]))==prior["coefficients"],
            "terminal outcomes affected single-pair weights")
        check["mixture"]=True
        recovery.append(check)
    save(out/"agreement.json",recovery)
    save(timing,cost)
    print("recovered",recovery,flush=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--schedule",type=Path)
    p.add_argument("--independent",action="store_true")
    p.add_argument("--strip",action="store_true")
    p.add_argument("--out",type=Path)
    p.add_argument("--timing",type=Path)
    args=p.parse_args()
    if args.independent:
        require(args.out and not args.schedule and not args.strip,"output folder only")
        independent(args.out)
    elif args.strip:
        require(args.schedule,"schedule path required")
        save(args.schedule,strip())
    else:
        require(args.schedule and args.out is not None and args.timing is not None,"output and timing paths required")
        run(args.schedule,args.out,args.timing)
