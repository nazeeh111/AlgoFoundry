"""Acquisition, differentiable charge fitting, and post-training finite tests."""
from collections import Counter
from functools import lru_cache
from itertools import product
from math import comb
from pathlib import Path
from time import process_time,perf_counter
import argparse
import json

import numpy as np

from .compress import write
from .edits import WIDTHS,CODES,brute,certify,count,decode,parse,shapes
from .fold import ARITIES,decode as source_decode,fold
from .selector import OPERATIONS,UNARIES

SEEDS=(101,211,307,401,503)
POOLS=("chain","paths","branch","given","incorrect")
TRANSITIONS=tuple(product(range(6),range(4)))
BOUNDS=np.cumsum((0,)+WIDTHS)
DESIGN=np.zeros((len(CODES),sum(WIDTHS)),dtype=float)
DESIGN[np.arange(len(CODES))[:,None],np.array(CODES)+BOUNDS[:-1]]=1
THREE="((()))"


def catalogue():
    names=[t for n in range(1,10) for t in shapes(n)]
    trees=[parse(t) for t in names]
    pools={k:[] for k in POOLS}
    for i,p in enumerate(trees):
        t=names[i]
        pools["branch"].append(i)
        if all(p.count(j)+int(a>=0)<=2 for j,a in enumerate(p)):
            pools["paths"].append(i)
        if t=="("*len(p)+")"*len(p):
            pools["chain"].append(i)
        if t==THREE:
            pools["given"].append(i)
            pools["incorrect"].append(i)
    # Build candidate predictions before requesting any scalar labels.
    scores=np.array([[count(p,c) for c in CODES] for p in trees],dtype=np.int16)
    return names,trees,pools,scores


def label(t):
    return brute(parse(t))


def possible(trans):
    return np.array([trans is None or c[:2]==trans for c in CODES])


def acquire(names,pool,scores,indices,trans):
    live=possible(trans)
    trials=list(indices)
    path=[]
    ranking_work=0
    status="budget"
    for _ in range(9):
        if not trials:
            status="exhausted"
            break
        ranking_work+=len(trials)*int(live.sum())
        best=-1
        for i in trials:
            answers=scores[i,live].tolist()
            hist=Counter(answers)
            pairs=comb(len(answers),2)-sum(comb(q,2) for q in hist.values())
            # Indices already follow (size, parenthesis string) order.
            if pairs>best:
                best=pairs
                choice=i
                votes=hist
        if best==0 and pool not in ("given","incorrect"):
            status="agreement"
            break
        trials.remove(choice)
        truth=label(names[choice])
        y=2 if pool=="incorrect" else truth
        live&=scores[choice]==y
        path.append(dict(shape=names[choice],index=choice,disagreement=best,
                         votes=dict(votes),answer=y,truth=truth,
                         survivors=np.flatnonzero(live).tolist()))
        if not live.any():
            status="inconsistent"
            break
    return dict(transition=trans,ranking_work=ranking_work,path=path,status=status,
                survivors=np.flatnonzero(live).tolist())


def split(w):
    return [w[i:j].tolist() for i,j in zip(BOUNDS,BOUNDS[1:])]


def loss_grad(w,allowed,alive):
    """The event is joint consistency. Differentiate its conditional log mass."""
    y=DESIGN@w
    def stats(mask):
        z=y[mask]
        v=np.exp(z-z.max())
        return float(z.max()+np.log(v.sum())),(v/v.sum())@DESIGN[mask]
    before,a=stats(allowed)
    after,b=stats(alive)
    return before-after,a-b


def fit(trial,seed,encoder=None):
    trans=trial["transition"]
    w=np.random.default_rng(seed).normal(0,.02,size=sum(WIDTHS))
    if trans is not None:
        if encoder is None:
            encoder=[[float(x==j) for j in range(n)] for x,n in zip(trans,WIDTHS[:2])]
        w[:10]=np.concatenate(encoder)
        if decode(split(w))[:2]!=trans:
            raise ValueError("checkpoint decoding differs from fixed conditions")
    allowed=possible(trans)
    steps=0
    m=np.zeros_like(w)
    v=np.zeros_like(w)
    def checkpoint():
        log=split(w)
        return dict(seed=seed,architecture="AF-edits-1",steps=steps,code=list(decode(log)),logits=log)
    versions=[checkpoint()]
    history=[]
    for item in trial["path"]:
        if not item["survivors"]:
            break
        alive=np.zeros(len(CODES),dtype=bool)
        alive[item["survivors"]]=True
        if (alive&~allowed).any():
            raise ValueError("incompatible prior")
        values=[]
        for _ in range(96):
            value,g=loss_grad(w,allowed,alive)
            values.append(value)
            if trans is not None:
                g[:10]=0
            steps+=1
            m=.9*m+.1*g
            v=.999*v+.001*g*g
            w-=.12*(m/(1-.9**steps))/(np.sqrt(v/(1-.999**steps))+1e-8)
        current=checkpoint()
        versions.append(current)
        history.append(dict(shape=item["shape"],values=values,after=loss_grad(w,allowed,alive)[0],
                            consistent=bool(alive[CODES.index(tuple(current["code"]))])))
    return dict(history=history,versions=versions)


def encoders():
    def source(file):
        return json.loads(Path(file).read_bytes())
    original=source("model/fold.json")
    control=source("model/parity-control.json")
    groups={"released":[original]*5,"parity":[control]*5}
    for name in ("5-joint","5-reverse","5-flip","3-joint"):
        rows=source("results/aggregate/"+name+".json")
        for k in range(3):
            groups[f"{name}-{k}"]=[r["versions"][k] for r in rows]
    for name,items in groups.items():
        for record in items:
            if list(source_decode(record["logits"]))!=record["code"]:
                raise ValueError("source decoder")
    return groups


def project():
    """Check what the original source observations force before optimization."""
    report={}
    for size in (3,5):
        info=json.loads(Path(f"results/aggregate/pair-{size}.json").read_bytes())
        families={"none":[], "first":[], "second":[], "both":[], "flip":[]}
        for c in product(*(range(n) for n in ARITIES)):
            a,f,g,*rest=c
            branch=sum(UNARIES[g][j]<<(2-i) for i,j in enumerate(OPERATIONS[f]))
            idx=a*32+branch*4+g
            pred=[]
            for table in info["tallies"]:
                bits=[bit for n,bit in zip(table[idx],rest[:4]) for _ in range(n)]
                pred.append(fold(bits,rest[-1]))
            for k,ok in [("none",True),("first",pred[0]==info["bits"][0]),
                         ("second",pred[1]==info["bits"][1]),("both",pred==info["bits"]),
                         ("flip",pred==info["bits"][::-1])]:
                if ok:
                    families[k].append((f,g))
        if len(families["both"])!=len(info["fits"]):
            raise ValueError("source projection mismatch")
        report[size]={k:dict(consistent=len(v),transitions=sorted(set(v))) for k,v in families.items()}
    return report


def teaching(names,indices,scores,correct):
    """Optimal full-information teaching over finite pools, after training."""
    allmask=(1<<len(CODES))-1
    desired=sum(1<<j for j in correct)
    outcomes={}
    for i in indices:
        observed=label(names[i])
        bits=sum(1<<int(j) for j in np.flatnonzero(scores[i]==observed))
        if bits&desired!=desired:
            raise ValueError("certificate disagrees with brute force")
        outcomes.setdefault(bits,names[i])
    smallest=min(outcomes,key=lambda mask:(mask.bit_count(),len(outcomes[mask]),outcomes[mask]))
    possible_mask=allmask
    for v in outcomes:
        possible_mask&=v
    reach={allmask:[]}
    while possible_mask not in reach:
        for bits,path in list(reach.items()):
            for mask,name in outcomes.items():
                reach.setdefault(bits&mask,path+[name])
    return dict(oracle_input=outcomes[smallest],oracle_remaining=smallest.bit_count(),
                attainable=possible_mask.bit_count(),identifies=desired==possible_mask,
                minimum_for_attainable=reach[possible_mask])


def tag(trans):
    return "scratch" if trans is None else "".join(map(str,trans))


def run(out,timing):
    out.mkdir(parents=True,exist_ok=True)
    t0,start=process_time(),perf_counter()
    names,trees,pools,scores=catalogue()
    t1=process_time()
    groups=encoders()
    decisions={}
    runs={}
    for pool,idx in pools.items():
        trials={tag(t):acquire(names,pool,scores,idx,t) for t in (None,)+TRANSITIONS}
        decisions[pool]=trials
        fits={}
        for k,records in groups.items():
            fits[k]=[fit(trials[tag(tuple(r["code"][1:3]))],seed,r["logits"][1:3])
                     for seed,r in zip(SEEDS,records,strict=True)]
        for k,t in trials.items():
            fits[k]=[fit(t,seed) for seed in SEEDS]
        write(out/(pool+".json"),fits)
        runs[pool]=fits
        print(pool,"completed",len(fits)*len(SEEDS),"runs",flush=True)
    selected=runs["chain"]["released"][0]["versions"][-1]
    write(out/"selected.json",selected)
    t2=process_time()
    certs=[dict(code=c,**certify(c)) for c in CODES]
    good=[j for j,r in enumerate(certs) if r["exact"]]
    proved={CODES[j] for j in good}
    levels=project()
    for k,records in levels.items():
        for item in records.values():
            item["useful"]=sum(any(c[:2]==t for c in proved) for t in item["transitions"])
    report=dict(correct=good,source=levels,pools={},oracle={})
    for pool,idx in pools.items():
        oracle=teaching(names,idx,scores,good) if pool!="incorrect" else None
        report["oracle"][pool]=oracle
        by_method={}
        for k,records in runs[pool].items():
            rows=[]
            for r in records:
                fixed=tuple(r["versions"][0]["code"][:2]) if k!="scratch" else None
                trial=decisions[pool][tag(fixed)]
                exact=[int(tuple(v["code"]) in proved) for v in r["versions"]]
                survivors=set(trial["survivors"])
                rows.append(dict(prior=tag(fixed),exact=exact,consistent=[int(x["consistent"]) for x in r["history"]],
                                 guaranteed=bool(survivors) and survivors<=set(good),
                                 status=trial["status"],queries=len(trial["path"])))
            by_method[k]=rows
        report["pools"][pool]=by_method
        print(pool,"oracle",oracle,"exact trajectories",
              {k:[v["exact"] for v in by_method[k]] for k in ("released","scratch")},flush=True)
    print("source",[(n,k,x["consistent"],x["useful"],len(x["transitions"]))
                    for n,table in levels.items() for k,x in table.items()])
    write(out/"certificates.json",certs)
    write(out/"decisions.json",decisions)
    write(out/"report.json",report)
    print("released",selected["code"],selected["steps"],"exact",tuple(selected["code"]) in proved)
    if timing:
        write(timing,dict(predict_cpu=t1-t0,fit_and_records_cpu=t2-t1,offline_cpu=process_time()-t2,
                          elapsed=perf_counter()-start,total_cpu=process_time()-t0))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=Path("build/edits"))
    p.add_argument("--timings",type=Path)
    a=p.parse_args()
    run(a.out,a.timings)
