"""Synthesize a pair of tables for an exact additive summary.

A block is summarized by nonnegative digits y, sum(w[i] * y[i]) <= n.
Split each digit as radix * coarse + remainder. Index the valid coarse
vectors and the full rectangle of remainders. The capacity includes
every remainder even at the boundary. Count exact coarse entries, not
unreachable IDs or code bits. The four-bit Rice shift is separate.
"""
from argparse import ArgumentParser
from functools import lru_cache
from math import prod
from pathlib import Path
from time import process_time,perf_counter
import json


WEIGHTS=(1,1,2,4,8,16,32,64)


def check(ok,s):
    if not ok:
        raise ValueError(s)


def count(steps,n):
    """Cardinality of the unbounded integer knapsack simplex."""
    ways=[1]*(n+1)
    for step in steps:
        for total in range(step,n+1):
            ways[total]+=ways[total-step]
    return ways[-1]


def split(lengths):
    """Two dense address tables, indexed by complementary digit sets."""
    h=len(lengths)
    half=1<<(h-1)
    total=prod(lengths)
    best=(total+2,0,0,0)
    for mask in range(1,half):
        m=prod(lengths[i] for i in range(h-1) if mask>>i&1)
        best=min(best,(m+total//m,mask,m,total//m))
    return best


def dyadic(weights,n,limit):
    """Best high-vector count among all power-of-two radices."""
    current=list(weights)
    volume=1
    result=[]
    while True:
        size=count(current,n)
        radices=[x//w for x,w in zip(current,weights,strict=True)]
        result.append(dict(entries=size,radices=radices,slots=volume*size))
        if volume*size>limit:
            return result
        # Last coordinate wins ties. This selects the displayed codec.
        j=min(range(len(weights)),key=lambda i:(current[i],-i))
        current[j]*=2
        volume*=2


def solve(weights,n,bits):
    """Exact optimum over integer radices 1,...,floor(n/w_i)+1."""
    check(len(weights)>=2 and all(type(x) is int and 1<=x<=n for x in weights),"weights")
    limit=1<<bits
    steps=list(weights)
    path=[1]*len(weights)
    base=count(steps,n)
    check(limit>=base,"no complete code at this budget")
    # Permutations of the same step sizes have identical dictionary size.
    @lru_cache(maxsize=65536)
    def evaluate(values):
        return count(values,n)
    stats=dict(complete=0,pruned=0,queries=0)
    best=limit+1
    winners=[]
    cost=10**30
    designs=[]
    def descend(i,volume,size):
        nonlocal best,cost
        if i==len(path):
            stats["complete"]+=1
            if size<best:
                winners.clear()
                best=size
            if size==best:
                winners.append(path.copy())
            if 8*size>=cost:
                return
            lengths=[1+n//y for y in steps]
            span,mask,left,right=split(lengths)
            # Fixed layout model. One 64-bit packed vector per coarse
            # point. Two 16- or 32-bit address tables. No alignment or
            # singleton table charged in this score.
            price=8*size+(2 if size<=65536 else 4)*span
            if price<cost:
                designs.clear()
                cost=price
            if price==cost:
                designs.append(dict(radices=path.copy(),entries=size,mask=mask,
                                    left=left,right=right,slots=volume*size))
            return
        descend(i+1,volume,size)
        for r in range(2,2+n//weights[i]):
            path[i]=r
            steps[i]=r*weights[i]
            stats["queries"]+=1
            subtotal=evaluate(tuple(sorted(steps)))
            if volume*r*subtotal<=limit:
                descend(i+1,volume*r,subtotal)
            else:
                stats["pruned"]+=1
        path[i]=1
        steps[i]=weights[i]
    descend(0,1,base)
    stats["evaluations"]=evaluate.cache_info().misses
    evaluate.cache_clear()
    return dict(weights=list(weights),capacity=n,bits=bits,initial=base,
                trials=stats,minimum=best,winners=winners,table_bytes=cost,designs=designs,
                powers=dyadic(weights,n,limit))


def write(path,data):
    blob=(json.dumps(data,sort_keys=True,separators=(",",":"))+"\n").encode()
    if not path.exists():
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as f:
            f.write(blob)
    check(path.read_bytes()==blob,"result differs from existing file")


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path)
    args=p.parse_args()
    records={}
    clocks={}
    for bits in (19,20):
        start=process_time(),perf_counter()
        data=solve(WEIGHTS,64,bits)
        clocks[str(bits)]=dict(cpu=process_time()-start[0],wall=perf_counter()-start[1])
        records[str(bits)]=data
        print(bits,data["minimum"],data["table_bytes"],data["designs"][0],clocks[str(bits)],flush=True)
    write(args.out,records)
    if args.timing:
        write(args.timing,clocks)
