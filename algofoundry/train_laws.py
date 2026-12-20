"""Acquire weights from scalar tree experiments. No test data are read."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from random import Random
from time import process_time,perf_counter
import argparse
import gzip
import json
from .interaction import require
from .laws import EquationFit,P,Y,S,connected,step,choice
from .realize import parents,shape
from .learn_interactions import write

PLAN="fb28f27609bba67c211e21864e12152426a4c356"
SEEDS=(101,211,307,401,503)
CUTS=(0,16,32,48,64,72,75,76,77,80,96,128,160)
POLICY_CUTS=(0,16,64,256,512,1024)


def generator(tag):
    return Random(int.from_bytes(sha256((PLAN+"/"+tag).encode()).digest(),"big"))


@lru_cache(None)
def supports(tree):
    """Inspect only the realized small graph. Count connected edge sets
    by internal edges and excess leaves, without the target recurrence."""
    p=parents(tree)
    terms=Counter()
    for mask in range(1,1<<(len(p)-1)):
        m=mask.bit_count()
        if m<2:
            continue
        degrees=Counter()
        for i in range(1,len(p)):
            if mask>>(i-1)&1:
                degrees[i]+=1
                degrees[p[i]]+=1
        if len(degrees)==m+1:
            leaves=sum(v==1 for v in degrees.values())
            terms[m-leaves,leaves-2]+=1
    return len(p),tuple(terms.items())


def query(tree,source):
    n,items=supports(tree)
    a,b,first,second=source
    return (n*a+(n-1)*b+
            sum(count*sum(w*r**i*s**j for w,r,s in (first,second)) for (i,j),count in items))


def source_record(rng,active=None):
    a,b=rng.randint(-7,7),rng.randint(-7,7)
    grid=range(-5,6)
    r,s=rng.sample(grid,2),rng.sample(grid,2)
    w=[rng.randint(1,5) for _ in range(2)]
    if active is None:
        if rng.randrange(2):
            w[1]*=-1
    elif active=="path":
        s[1]=s[0]
    else:
        r[1]=r[0]
    return [a,b,*[list(t) for t in zip(w,r,s)]]


def pack(filename,items):
    raw=(json.dumps(items,separators=(",",":"),sort_keys=True)+"\n").encode()
    with filename.open("xb") as f:
        with gzip.GzipFile(fileobj=f,mode="wb",filename="",mtime=0) as z:
            z.write(raw)
    return sha256(raw).hexdigest()


def fit_equations(out):
    rng=generator("algebra")
    inputs=[]
    for _ in range(160):
        source=source_record(rng)
        raw={k:query(k,source) for k in P+Y}
        vector=[connected(t,raw) for t in P[2:]+Y[:3]]
        inputs.append(dict(source=source,observed=[raw[t] for t in P+Y],coefficients=vector))
    write(out/"profiles.json",dict(plan=PLAN,shapes=[shape(t) for t in P+Y],items=inputs))
    shuffled=list(range(len(inputs)))
    generator("shuffled").shuffle(shuffled)
    summary={}
    for kind in ("connected","raw","smaller","repeat","shuffled"):
        start=process_time()
        learner=EquationFit(n=8 if kind=="raw" else 6,degree=2 if kind=="smaller" else 3)
        snapshots={0:learner.snapshot()}
        for j in range(160):
            index=j%16 if kind=="repeat" else j
            data=inputs[index]
            x=data["observed"][:8] if kind=="raw" else data["coefficients"][:6]
            if kind=="shuffled":
                y=inputs[shuffled[j]]["coefficients"][6]
            elif kind=="raw":
                y=data["observed"][8]
            else:
                y=data["coefficients"][6]
            learner.update(x,y)
            if (j+1) in CUTS:
                snapshots[j+1]=learner.snapshot()
        model=learner.state()
        history=learner.history
        compact={i:{k:v for k,v in state.items() if k!="space"} for i,state in snapshots.items()}
        digest=pack(out/(kind+".json.gz"),snapshots)
        write(out/(kind+".json"),dict(sha256=digest,history=history,versions=compact,
                                     shuffle=shuffled if kind=="shuffled" else None))
        summary[kind]=dict(width=len(snapshots[0]["space"]),remaining=model["remaining"],
                           nonzero=sum(bool(t) for t in (model["weights"] or [])),
                           first=next((i+1 for i,h in enumerate(history) if h["left"]==1),None))
        if kind=="connected":
            write(out/"selected.json",model)
        print(kind,summary[kind],"CPU",process_time()-start,flush=True)
    return summary


def fit_policy(out):
    rng=generator("choice")
    flags=["path","fork"]*512
    rng.shuffle(flags)
    records=[]
    shapes=P[:5]+(Y[0],S[2])
    for flag in flags:
        task=source_record(rng,flag)
        values={t:query(t,task) for t in shapes}
        d,u,v,aa,bb=[connected(t,values) for t in (P[2],P[3],Y[0],P[4],S[2])]
        hits=[d*aa!=u*u,d*bb!=v*v]
        require(sum(hits)==1,"nonidentifying task")
        stats=[values[P[0]],values[P[1]]-2*values[P[0]],d,u,v]
        records.append(dict(source=task,observed=[values[k] for k in shapes],
                            statistics=stats,answer=int(hits[0])))
    write(out/"policies.json",dict(shapes=[shape(t) for t in shapes],records=records))
    results={}
    for seed in SEEDS:
        actor=generator("weights-"+str(seed))
        weights=[actor.gauss(0,.05) for _ in range(7)]
        versions={0:weights}
        trajectory=[]
        for j,row in enumerate(records):
            before=choice(weights,row["statistics"])
            weights=step(weights,row["statistics"],row["answer"],j)
            trajectory.append([before,weights])
            if j+1 in POLICY_CUTS:
                versions[j+1]=weights
        digest=pack(out/("steps-"+str(seed)+".json.gz"),trajectory)
        results[seed]=dict(weights=versions,sha256=digest)
    write(out/"order.json",results)
    write(out/"order-selected.json",dict(seed=SEEDS[0],steps=1024,weights=results[SEEDS[0]]["weights"][1024]))
    return dict(seeds=SEEDS,steps=1024,measured_per_task=7)


def train(out,costs):
    start,clock=process_time(),perf_counter()
    out.mkdir(parents=True,exist_ok=False)
    p=fit_policy(out)
    mark=process_time()
    f=fit_equations(out)
    write(out/"summary.json",dict(plan=PLAN,policy=p,equations=f,
                                  profiles=160,measured_per_profile=10))
    if costs:
        write(costs,dict(policy_cpu=mark-start,cpu=process_time()-start,elapsed=perf_counter()-clock))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path("build/law-training"))
    parser.add_argument("--costs",type=Path)
    opts=parser.parse_args()
    train(opts.out,opts.costs)
