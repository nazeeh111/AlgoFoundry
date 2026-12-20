"""Construct paired worst cases and search for the first distinguishing tree.

The search algorithm in distinguish.py does not inspect the predicted
order or the construction. The oracles below expose ordinary values on
whole trees by summing connected weights. Their linear presentations
have one presence and one total coordinate plus a residual state.
"""
from pathlib import Path
from time import process_time,perf_counter
from itertools import accumulate
import argparse
import json
from .interaction import require
from .distinguish import Program,separate


def bounds(m):
    require(type(m) is int and m>0,"positive residual dimension")
    length=[(0,())]
    radius=[]
    for n in range(1,m+1):
        def candidate(j,factor):
            size,blocks=length[n-j]
            return factor*(1+size),blocks+(j,)
        length.append(max(candidate(j,j) for j in range(1,n+1)))
        radius.append(max(candidate(j,2*j+1) for j in range(1,n+1)))
    return length,radius


def extremal(blocks,theta):
    """Use ordinary weighted states. Last power wraps when theta is one."""
    require(theta in (0,1) and blocks and all(q>0 for q in blocks),"bad block list")
    n=sum(blocks)
    offsets=[0,*accumulate(blocks)]
    # c = detached score, p = unmarked input flag. Single trees have p=1.
    def extend(x):
        p,c,*u=x
        v=[0]*n
        v[0]=p
        for i in range(1,len(blocks)):
            v[offsets[i]]+=u[offsets[i]-1]
            v[offsets[i-1]]+=u[offsets[i+1]-1]
        return (p,c+u[blocks[0]-1],*v)
    def glue(x,y):
        p,c,*u=x
        a,b,*v=y
        score=p*b+a*c
        w=[p*z+a*t for t,z in zip(u,v)]
        for k,q in enumerate(blocks):
            start=offsets[k]
            for i in range(q):
                if not u[start+i]:
                    continue
                score+=u[start+i]*v[start+q-1-i]
                for j in range(q):
                    if not v[start+j]:
                        continue
                    s=i+j+1
                    if s<q or (k==len(blocks)-1 and theta):
                        w[start+s%q]+=u[start+i]*v[start+j]
        return (p*a,score,*w)
    return Program((1,0,*([0]*n)),extend,glue,lambda x:x[1])


def run(limit,out,costs=None):
    t0,u0=process_time(),perf_counter()
    length,ds=bounds(limit)
    items=[]
    for m,(expected,blocks) in enumerate(ds,1):
        pair=extremal(blocks,0),extremal(blocks,1)
        rep=separate(*pair)
        row=dict(m=m,word_bound=length[m][0],edge_bound=expected,blocks=blocks,answer=rep)
        items.append(row)
        require(rep["different"] and rep["order"]==expected+1,
                "witness did not meet predicted order "+str((m,expected,blocks,rep["order"])))
        require(len(rep["nodes"])<=2*(m+2),"span overflow")
        print(m,expected+1,len(rep["nodes"]),rep["tested"],blocks,flush=True)
    with out.open("x") as f:
        f.write(json.dumps(items,sort_keys=True,separators=(",",":"))+"\n")
    if costs:
        with costs.open("x") as f:
            json.dump(dict(cpu=process_time()-t0,elapsed=perf_counter()-u0),f)
            f.write("\n")


if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--limit",type=int,default=12)
    a.add_argument("--out",type=Path,default=Path("build/radius.json"))
    a.add_argument("--costs",type=Path)
    opts=a.parse_args()
    opts.out.parent.mkdir(parents=True,exist_ok=True)
    run(opts.limit,opts.out,opts.costs)
