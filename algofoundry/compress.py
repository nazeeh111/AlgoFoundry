"""Fit a four-coefficient ranker from generated scalar-filter experience.

No target cases or test comparisons are read here. See docs/compression-plan.md.
"""
from collections import defaultdict
from itertools import combinations, combinations_with_replacement, product
from pathlib import Path
import argparse
import hashlib
import json
import random
import time
import numpy as np

from .cactus import as_matrix
from .bridge import encode
from .cactus_compiler import cycle_blocks
from verification.structures import independent

NAMES = ["none", "cycle", "odd", "two-0", "two-1", "two-many",
         "higher-0", "higher-1", "higher-many"]
SEEDS = (101,211,307,401,503)
WEIGHTS = sorted(product(range(-2,3),repeat=4),key=lambda w:(sum(map(abs,w)),w))
HYPOTHESES = sorted(product(range(len(NAMES)),WEIGHTS),
                    key=lambda p:(sum(map(abs,p[1])),p[0],p[1]))
INDICES = np.array([i for i,w in HYPOTHESES])
COEFFICIENTS = np.array([w for i,w in HYPOTHESES],dtype=np.int16)


def bridge(n, end=()):
    for _ in range(n-1):
        end = ((end,),)
    return (end,)


def ring(n):
    return ((),)*(n-1)


def sources():
    for n in range(3,10):
        yield "trees", ("path",n), (bridge(n-1),)
    for lengths in combinations_with_replacement(range(1,4),3):
        yield "trees", ("arms",*lengths), tuple(map(bridge,lengths))
    for a,b in combinations_with_replacement(range(3,7),2):
        for r in range(1,5):
            yield "cycles", ("two",a,b,r), (ring(a),bridge(r,(ring(b),)))
    for a,b,m,r,s in product((3,4),(3,4),range(3,7),range(1,4),range(1,4)):
        if (a,r) > (b,s):
            continue
        for offset in range(1,m//2+1):
            mid = list(ring(m))
            mid[offset-1] = (bridge(s,(ring(b),)),)
            yield "cycles", ("three",a,b,m,r,s,offset), (ring(a),bridge(r,(tuple(mid),)))


def reconstruct(taps):
    """All four-entry witnesses, derived directly from scalar tap positions."""
    keys = defaultdict(list)
    for a,b in combinations(sorted(taps),2):
        keys[b-a].append((a,b))
    groups = set()
    for pairs in keys.values():
        for p,q in combinations(pairs,2):
            entries = tuple(sorted(p+q))
            if len(set(entries))==4:
                groups.add(entries)
    groups = sorted(groups)
    inc = defaultdict(list)
    for i,terms in enumerate(groups):
        for x in terms:
            inc[x].append(i)
    graph = [set() for _ in groups]
    for indices in inc.values():
        if len(indices)>2:
            raise ValueError("entry in too many witnesses")
        if len(indices)==2:
            u,v = indices
            if v in graph[u]:
                raise ValueError("nonlinear intersection")
            graph[u].add(v)
            graph[v].add(u)
    return graph


def describe(graph):
    """Return (d,s,bit mask), with the full observation grammar."""
    degree = list(map(len,graph))
    flags = [0]*len(graph)
    for ring_nodes in cycle_blocks(graph):
        n = len(ring_nodes)
        twos = sum(degree[v]==2 for v in ring_nodes)
        bits = 2 + ((n%2)<<2) + (1<<(3+min(2,twos))) + (1<<(6+min(2,n-twos)))
        for u in ring_nodes:
            if degree[u]==2:
                flags[u] = bits
    return [(d, sum(degree[v] for v in graph[i]), flags[i]) for i,d in enumerate(degree)]


def samples():
    for family, name, tree in sources():
        t, squares = as_matrix(tree)
        scalar = encode(t)
        taps = [e[2] for e in scalar.edges]
        graph = reconstruct(taps)
        if len(squares)!=len(graph) or max(map(len,graph))>3:
            raise ValueError("incorrect scalar encoding")
        cycles = cycle_blocks(graph)
        if (not cycles)!=(family=="trees") or (cycles and min(map(len,graph))<2):
            raise ValueError("source definition broken")
        best, values = independent(graph)
        yield dict(family=family, name=name, taps=taps, features=describe(graph),
                   direct=len(taps)-1, savings=values, optimum_saving=best)


def split(data, seed=None):
    rng = random.Random(seed)
    out = {"trees":[], "cycles":[]}
    for item in data:
        y = item["savings"].copy()
        if seed is not None:
            rng.shuffle(y)
        best = max(y)
        out[item["family"]].append((item["features"],y,best))
    return out


def variants(data):
    d = split(data)
    a,b = d["trees"],d["cycles"]
    yield "joint", a,b
    yield "only_cycles", [],b
    yield "repeat", a,[a[i%len(a)] for i in range(len(b))]
    for seed in SEEDS:
        q = split(data,seed)
        yield "shuffled_"+str(seed), q["trees"],q["cycles"]


def vector(obs, node):
    d,s,bits = node
    return (d,s,d,s) if bits >> obs & 1 else (d,s,0,0)


def dot(w,x):
    return w[0]*x[0]+w[1]*x[1]+w[2]*x[2]+w[3]*x[3]


def score(head,node):
    return dot(head["w"],vector(head["obs"],node))


def update(loss,task):
    """Accumulate exact 0-1 losses for all 9 x 625 discrete heads."""
    features, values, best = task
    if min(values)==best:
        return
    def highest(nodes):
        result = np.full(len(loss),-32000,dtype=np.int16)
        for d,s,mask in set(nodes):
            a,b,c,e = COEFFICIENTS.T
            pred = d*a + s*b + ((mask >> INDICES) & 1)*(d*c+s*e)
            np.maximum(result,pred.astype(np.int16),out=result)
        return result
    good = highest(x for x,v in zip(features,values) if v==best)
    bad = highest(x for x,v in zip(features,values) if v<best)
    loss += bad>=good


def select(loss):
    index = int(loss.argmin())
    obs, w = HYPOTHESES[index]
    return dict(obs=obs, w=w, errors=int(loss[index]), perfect=int(np.sum(loss==0)))


def discrete(a,b):
    loss = np.zeros(len(HYPOTHESES),dtype=np.int64)
    path = [select(loss)]
    for j,part in enumerate((a,b)):
        for task in part:
            update(loss,task)
            path.append(select(loss))
        if not j:
            boundary = len(path)-1
    event = dict(early=path[boundary], late=path[-1], history=path)
    return event,loss


def constraints(task, i):
    features, values, best = task
    positive,negative = set(),set()
    for x,v in zip(features,values,strict=True):
        (positive if v==best else negative).add(vector(i,x))
    return sorted(positive),sorted(negative)


def violation(row, coeffs):
    good,bad = row
    if bad:
        g = min(good,key=lambda x:-dot(coeffs,x))
        b = min(bad,key=lambda x:-dot(coeffs,x))
        if dot(coeffs,b)>=dot(coeffs,g):
            return g,b
    return None


def perceptron(a,b):
    heads = []
    events = []
    for j in range(len(NAMES)):
        w = (0,)*4
        fits = []
        for items in (a,a+b):
            rows = [constraints(t,j) for t in items]
            mistakes = []
            for epoch in range(32):
                count = 0
                for row in rows:
                    error = violation(row,w)
                    if error is not None:
                        g,d = error
                        w = tuple(x+y-z for x,y,z in zip(w,g,d))
                        count += 1
                mistakes.append((w,count))
            fits.append(dict(obs=j,w=w,errors=sum(violation(t,w) is not None for t in rows)))
            events.append(dict(obs=j,phase=len(fits),epochs=mistakes))
        heads.append(fits)
    def winner(i):
        return min((fit[i] for fit in heads),
                   key=lambda h:(h["errors"],sum(map(abs,h["w"])),h["obs"],h["w"]))
    return dict(early=winner(0),late=winner(1),history=events,heads=heads)


def write(path,data):
    raw = (json.dumps(data,sort_keys=True,separators=(",",":"))+"\n").encode()
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError(f"mismatch at {path}, use a fresh destination")
    else:
        with path.open("xb") as out:
            out.write(raw)
    return hashlib.sha256(raw).hexdigest()


def train(dst):
    dst.mkdir(parents=True,exist_ok=True)
    start = time.process_time()
    examples = list(samples())
    hashes = {"source.json":write(dst/"source.json",examples)}
    print("samples",len(examples),"max faces",max(len(x["features"]) for x in examples),flush=True)
    for label,a,b in variants(examples):
        record,loss = discrete(a,b)
        result = dict(exact=record,perceptron=perceptron(a,b),counts=(len(a),len(b)))
        if label=="joint":
            result["losses"]=loss.tolist()
        key = label+".json"
        hashes[key] = write(dst/key,result)
        print(label,"discrete",record["late"],"perceptron",result["perceptron"]["late"],flush=True)
    write(dst/"freeze.json",dict(files=hashes,names=NAMES))
    print("CPU seconds",round(time.process_time()-start,4))


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=Path("build/compression"))
    train(p.parse_args().out)
