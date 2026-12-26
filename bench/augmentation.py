"""Find a minimum extension of the original measurement batch.

Search one adverse reply branch. Use the same batch for the other
three only after verifying it on all responses. Retrieve measurements
on demand. The lower certificate supplied by the numeric relaxation
is a conjecture until checked by verification/extension_bound.py.
"""
from argparse import ArgumentParser
from collections import defaultdict
from fractions import Fraction as F
from functools import lru_cache
from math import lcm
from pathlib import Path
import warnings

from algofoundry.anticipate import PrefixModel
from algofoundry.completion import alternate
from algofoundry.deletions import refits
from algofoundry.ledger import minimum_cover,necessary
from algofoundry.screen import measure,Gate,canonical
from algofoundry.trace_fit import encode
from algofoundry.train_correction import clock,duration,prepare,read,save
from algofoundry.two_attempts import Segment,START,EXPLORE,require


def suggest(conditions,tag):
    import numpy as np
    from scipy.optimize import linprog,OptimizeWarning
    from scipy.sparse import coo_matrix
    labels=sorted(set().union(*(r.keys() for n,r in conditions)),key=tag)
    ix={k:i for i,k in enumerate(labels)}
    a=np.zeros((len(conditions),len(labels)),np.int32)
    b=np.array([q for q,row in conditions],np.int32)
    for i,(q,row) in enumerate(conditions):
        for k,w in row.items():
            a[i,ix[k]]=min(q,w)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore",OptimizeWarning)
        result=linprog(np.ones(len(labels)),-coo_matrix(a),-b,bounds=(0,None),
                       method="highs",options={"threads":1})
    require(result.success,"could not find a fractional witness")
    weights=[F(float(-v)).limit_denominator(10000) for v in result.ineqlin.marginals]
    scale=lcm(*(t.denominator for t in weights))
    return scale,[int(t*scale) for t in weights]


def search(batch,previous):
    names=[r["task"] for r in batch]
    tasks=[prepare(dict(key=k,spec=r["geometry"]["spec"],bits=r["geometry"]["bits"]))
           for k,r in zip(names,batch,strict=True)]
    section=Segment(START,EXPLORE)
    models=[PrefixModel(t.h,t.split,section) for t in tasks]
    gate=Gate(canonical())
    indices={k:i for i,k in enumerate(names)}

    def tag(pair):
        i,p=pair
        return names[i],"".join(map(str,p))

    def key(k,p):
        return indices[k],tuple(map(int,p))

    base={key(r["task"],code) for r in batch for code in r["paths"]}
    preferred={key(*row) for row in previous["extras"]}
    world=next(w for w in previous["worlds"] if [z[-1] for z in w["answers"]]==[True,False])
    answers={key(k,c):y for k,c,y in world["answers"]}
    targets=[v[0] for v in world["fits"]]
    record={}
    uncertain=set()

    def outcome(i,p):
        if (i,p) not in record:
            passed,_=gate.evaluate(measure(tasks[i],p))
            if passed is None:
                if (i,p) in answers:
                    passed=answers[i,p]
                else:
                    require((i,p) not in base,"unknown reply in original batch")
                    uncertain.add((i,p))
                    passed=True
            record[i,p]=passed
        return record[i,p]

    for i,p in sorted(base|preferred):
        outcome(i,p)

    @lru_cache(maxsize=None)
    def trial(i,p):
        return models[i].predict(p,outcome(i,p))

    @lru_cache(maxsize=None)
    def regions(i,paths):
        return encode(trial(i,p) for p in paths)

    @lru_cache(maxsize=None)
    def visit(x,y):
        return [list(model.run(x,y,lambda p:outcome(i,p))) for i,model in enumerate(models)]

    def getfits(selected):
        logs=defaultdict(list)
        for i,p in sorted(base|selected):
            logs[i].append(p)
        return refits([regions(i,tuple(logs[i])) for i in range(len(tasks))])

    used=set()
    requirements=[]
    witnesses=[]
    history=[]
    chosen=set()
    while True:
        fits=getfits(chosen)
        bad=defaultdict(list)
        for j,f in enumerate(fits):
            if f.unresolved is not None:
                bad[f.unresolved].append(j)
            else:
                require(targets[j]==f.loss,"wrong settled result")
        history.append(dict(additions=list(map(tag,sorted(chosen))),challenges=sorted(bad),
                      constraints=len(requirements),observations=len(record)))
        print("Added",len(chosen),"rivals",len(requirements),"pending",sum(map(len,bad.values())),flush=True)
        if not bad:
            break
        size=len(requirements)
        for (x,y),entries in sorted(bad.items()):
            queries=visit(x,y)
            for j in entries:
                require(j>0,"unexpected full-fit ambiguity")
                for quota,row in necessary(queries,base,chosen,j-1,targets[j]):
                    code=quota,tuple(sorted(row.items()))
                    if code not in used:
                        used.add(code)
                        witnesses.append((x,y,names[j-1]))
                        requirements.append((quota,row))
        require(len(requirements)>size,"stalled cover")
        chosen=minimum_cover(requirements,preferred=preferred)
        require(not chosen&uncertain,"chosen vector requires a new price")

    charge,prices=suggest(requirements,tag)
    rivals=[(*k,w) for k,w in zip(witnesses,prices,strict=True) if w]
    alternatives=[]
    for i,p in sorted(uncertain):
        t=tasks[i]
        v=measure(t,p)
        alt=alternate([F(x,v.unit) for x in v.values],v.limit,t.opt.real*t.gain)
        alternatives.append((*tag((i,p)),alt))
    proof=dict(charge=charge,rivals=rivals,successful_curves=alternatives)
    require(not any(t.submissions or t.log for t in tasks),"terminal oracle accessed")
    return list(map(tag,sorted(chosen))),proof,dict(history=history,measured=len(record),
        schedule=[(*tag(k),v) for k,v in record.items()],disclosed=list(map(tag,answers)))


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--timing",type=Path,required=True)
    args=parser.parse_args()
    start=clock()
    args.out.mkdir(parents=True,exist_ok=False)
    extra,proof,history=search(read("results/measurement-model/batch.json"),read("results/replies/decisions.json"))
    save(args.out/"seven.json",extra)
    save(args.out/"lower.json",proof)
    save(args.out/"history.json",history)
    save(args.timing,duration(start))
