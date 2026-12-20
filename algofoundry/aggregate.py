"""Find matched teaching experiments that also identify the final operator.

This search runs on every assignment of edge lengths to small unlabelled
skeletons. Target labels come from exact optimization of the junctions.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import product
from pathlib import Path
from time import process_time
import argparse
import json
import numpy as np

from .bridge import encode
from .boundary import compile_program
from .cactus_compiler import squares
from .compress import write
from .grow_test import read
from .selector import prepare, classify
from .fold import ARITIES, decode, fold
from .selector_eval import policies, trial
from .selector_pools import task
from .train_selector import SEEDS, SPACE

CODES = np.asarray(list(product(*(range(n) for n in ARITIES))),dtype=np.int16)
INDEX = np.cumsum((0,)+ARITIES)
DESIGN = np.zeros((len(CODES),sum(ARITIES)))
DESIGN[np.arange(len(CODES))[:,None],CODES+INDEX[None,:-1]] = 1
BITS = np.asarray(list(product((0,1),repeat=4)), dtype=np.int16)


def shapes():
    for n in range(1,6):
        yield n,"chain",[(i,i+1) for i in range(n-1)]
        if n>=4:
            links=[(0,1),(0,2),(0,3)]
            if n==5:
                links.append((3,4))
            yield n,"fork",links


def complete(n,inner):
    edges = list(inner)
    for v in range(n):
        for _ in range(3-sum(v in e for e in inner)):
            edges.append((v,len(edges)+1))
    return edges


def template(n,inner,mask):
    return dict(n=n,links=[[a,b,5+((mask>>i)&1)] for i,(a,b) in enumerate(complete(n,inner))],
                cycles=[19]*(n+2))


def full_folds(ones,total):
    """All six reductions on a nonempty even number of proposals."""
    if total<2 or total%2:
        raise ValueError("even batch expected")
    return np.stack([np.zeros_like(ones),ones==total,ones%2,ones>0,
                     1-ones%2,np.ones_like(ones)],axis=-1).astype(bool)


def all_outputs(n,edges):
    """Compute all 6,144 outputs for every length assignment in one batch.

    The two proposals on each link are its two interior endpoints. A
    binary unary map raised to a positive power is its first or second
    iterate according to parity. No assumption is made about its table.
    """
    masks = np.arange(1<<len(edges))[:,None]
    enc = np.asarray(list(product(range(2),range(8),range(4))),dtype=np.int16)
    anchor,branch,unary = enc.T
    nb = [[] for _ in range(n)]
    for i,(u,v) in enumerate(edges):
        nb[u].append((v,i))
        if v<n:
            nb[v].append((u,i))

    def cross(x,i,endpoint):
        one = (unary>>(1-x))&1
        two = (unary>>(1-one))&1
        odd = ((masks>>i)&1) ^ int(endpoint)
        return np.where(odd,one,two)

    @lru_cache(maxsize=None)
    def send(u,v):
        if u>=n:
            return anchor
        z = sum(cross(send(w,u),i,False) for w,i in nb[u] if w!=v)
        return (branch>>(2-z))&1

    counts = np.zeros((len(masks),len(enc),4),dtype=np.int16)
    counts[:,:,3] = 2*(n+2)
    for i,(u,v) in enumerate(edges):
        x,y = send(u,v),send(v,u)
        for tally in (x+cross(y,i,True), y+cross(x,i,True)):
            for k in range(3):
                counts[:,:,k] += (tally==k)
    send.cache_clear()
    votes = full_folds(counts@BITS.T,6*(n+1))
    return votes.reshape(len(masks),-1),counts


def objectives(n,edges):
    """Optimize all internal junction subsets. Terminal junctions may be omitted."""
    masks = np.arange(1<<len(edges))[:,None]
    chosen = np.arange(1<<n)[None,:]
    value = np.zeros((len(masks),chosen.size),dtype=np.int16)+9*(n+2)
    for u in range(n):
        value += (chosen>>u)&1
    for i,(u,v) in enumerate(edges):
        length = 5+((masks>>i)&1)
        value += (length-((chosen>>u)&1)-((chosen>>v)&1))//2
    best = value.max(axis=1)
    required = np.bitwise_and.reduce(np.where(value==best[:,None],chosen,(1<<n)-1),axis=1)
    # Any mandatory junction forbids its adjacent proposals. Conversely
    # every neighbor of a nonmandatory junction can be taken separately.
    return best,required


def search():
    report=[]
    for n,name,inner in shapes():
        edges = complete(n,inner)
        answers,counts = all_outputs(n,edges)
        scores,mandatory = objectives(n,edges)
        yes = mandatory!=0
        outputs = [int.from_bytes(r.tobytes(),"little") for r in np.packbits(answers,axis=1)]
        groups=defaultdict(lambda:[[],[]])
        for i,score in enumerate(scores.tolist()):
            groups[i.bit_count(),score][int(yes[i])].append(i)
        result = Counter()
        first = None
        for (weight,opt),(safe,unsafe) in groups.items():
            for lo in safe:
                for hi in unsafe:
                    survivors = (outputs[hi]&~outputs[lo]).bit_count()
                    result[survivors] += 1
                    if survivors==2:
                        row = (weight,lo,hi,opt)
                        if first is None or row<first:
                            first = row
        record = dict(n=n,shape=name,assignments=len(outputs),positive=int(sum(yes)),
                      pairs=sum(result.values()),unique=result[2],first=first,
                      histogram={str(k):v for k,v in sorted(result.items())})
        print(n,name,len(outputs),sum(result.values()),result[2],first,flush=True)
        report.append(record)
    return report


def objective(w,live):
    total = DESIGN@w
    def dist(x):
        m = x.max()
        z = np.exp(x-m)
        return m+np.log(z.sum()),z/z.sum()
    a,p = dist(total)
    b,q = dist(total[live])
    p[live] -= q
    return float(a-b), p@DESIGN


def optimize(scores,y,order,seed):
    w = np.random.default_rng(seed).normal(0,.02,size=sum(ARITIES))
    m,v = np.zeros_like(w),np.zeros_like(w)
    choices = np.ones(len(CODES),dtype=bool)
    steps = 0
    def snapshot():
        rows = [w[i:j].tolist() for i,j in zip(INDEX,INDEX[1:])]
        return dict(architecture="AF-fold-1",seed=seed,steps=steps,logits=rows,code=list(decode(rows)))
    versions = [snapshot()]
    history = []
    for j in order:
        choices &= scores[j]==y[j]
        if not np.any(choices):
            history.append(dict(j=j,answer=y[j],remaining=0))
            break
        losses = []
        for _ in range(96):
            loss,gradient = objective(w,choices)
            losses.append(loss)
            steps += 1
            m = .9*m+.1*gradient
            v = .999*v+.001*gradient*gradient
            w -= .12*(m/(1-.9**steps))/(np.sqrt(v/(1-.999**steps))+1e-8)
        current = snapshot()
        idx = np.flatnonzero(np.all(CODES==current["code"],axis=1)).item()
        versions.append(current)
        history.append(dict(j=j,answer=y[j],remaining=int(choices.sum()),loss=losses,
                            after=objective(w,choices)[0],match=bool(choices[idx])))
    return dict(versions=versions,history=history)


def replay(models):
    """Retrospective evaluation on the two earlier test collections."""
    root = Path("results/selector-test")
    rules = sorted(set(map(tuple,models.values())))
    count = Counter()
    err = {r:Counter() for r in rules}
    for f in sorted(root.glob("*-*.json")):
        for panel in json.loads(f.read_bytes()):
            for instance in panel["instances"]:
                _,g = squares(task(instance["spec"]))
                prep = prepare(g,instance["proposals"])
                label = any(instance["forced"][j]<instance["best"] for j in instance["proposals"])
                count["matrix"] += 1
                for r in rules:
                    actual = fold(classify(prep,r[:-1]),r[-1])
                    err[r]["matrix"] += int(actual!=label)
    for item in json.loads((root/"trees.json").read_bytes())["cases"]:
        p = prepare(list(map(set,item["adj"])),item["proposals"])
        for r in rules:
            answer = classify(p,r[:-1])
            for name,k in [("single",1),("four",4),("tree",len(answer))]:
                for t in range(0,len(answer),k):
                    out = fold(answer[t:t+k],r[-1])
                    err[r][name] += int(out!=max(item["blocked"][t:t+k]))
                    if r==rules[0]:
                        count[name] += 1
    return dict(denominators=dict(count),errors={k:dict(err[tuple(r)]) for k,r in models.items()})


def design(n,masks):
    inner = [(i,i+1) for i in range(n-1)]
    spec = [template(n,inner,m) for m in masks]
    outs,counts = all_outputs(n,complete(n,inner))
    a,b = masks
    # Order of the unfactored language. Anchor, branch, unary, readout, fold.
    full = np.flatnonzero(~outs[a] & outs[b])
    all_fits = [list(map(int,np.unravel_index(t,(2,8,4,16,6)))) for t in full]
    ids = np.asarray(read(Path("results/growth"))["source"]["initial_ids"],dtype=np.int64)
    certs = json.loads(Path("results/grow_test/certificates.json").read_bytes())
    committee = policies(Path("results/selector"))
    study = trial(spec,committee,ids,certs,Counter())
    scores,answers = [],[]
    for record in study["instances"]:
        t = task(record["spec"])
        _,graph = squares(t)
        prep = prepare(graph,record["proposals"])
        ones = np.array([sum(classify(prep,c.tolist())) for c in SPACE])
        scores.append(full_folds(ones,len(record["proposals"])).reshape(-1))
        answers.append(int(any(record["forced"][i]<record["best"] for i in record["proposals"])))
        rows = [[] for _ in range(t.m)]
        for v,w,*_ in t.edges:
            rows[v].append(w)
        record["rows"] = rows
        scalar = encode(t)
        record["taps"] = [e[2] for e in scalar.edges]
        record["program"],_ = compile_program(scalar,audit=True)
        print(n,len(graph),len(record["proposals"]),record["best"],sum(record["gates"]),
              len(record["taps"]),len(record["program"]["ops"]),flush=True)
    if answers!=[0,1]:
        raise ValueError("opposite outcome not verified")
    fits = CODES[(~scores[0])&scores[1]].tolist()
    print("full/factored paired",len(full),len(fits),flush=True)
    return dict(query=study, bits=answers, inputs=masks, full=all_fits, fits=fits,
                tallies=counts[masks].tolist()),np.asarray(scores)


def collect(dest):
    dest.mkdir(parents=True,exist_ok=True)
    write(dest/"search.json",search())
    models={}
    for n,masks,tests in [
        (5,[48,3],["joint","reverse","negative","positive","flip"]),
        (3,[12,68],["joint","reverse"])]:
        obj,scores = design(n,masks)
        write(dest/f"pair-{n}.json",obj)
        for name in tests:
            order = dict(joint=[0,1],reverse=[1,0],negative=[0,0],positive=[1,1],flip=[0,1])[name]
            labels = [1,0] if name=="flip" else [0,1]
            fits = [optimize(scores,labels,order,seed) for seed in SEEDS]
            if n==5 and name=="joint":
                write(dest/"selected.json",fits[0]["versions"][-1])
            for r in fits:
                src = r["versions"][-1]
                models[f'{n}-{name}-{src["seed"]}'] = src["code"]
            write(dest/f"{n}-{name}.json",fits)
            print(n,name,Counter(tuple(x["versions"][-1]["code"]) for x in fits),flush=True)
    outcomes = replay(models)
    write(dest/"reuse.json",outcomes)
    print(outcomes["denominators"],outcomes["errors"]["5-joint-101"],flush=True)


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=Path("build/aggregate"))
    start = process_time()
    collect(p.parse_args().out)
    print("CPU",process_time()-start)
