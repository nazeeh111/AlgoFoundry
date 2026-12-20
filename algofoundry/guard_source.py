"""Turn verified graph enumerations into incomplete search histories.

This module has no path to differentiation tasks or larger graph orders.
An example contains only measurements that were fixed before completion.
A successful extension is a safety control, never a learnable exception.
"""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import json
import numpy as np
from .scan import check
from .scan_bound import tests

PLAN="e251ec9c15cf22c3fc8a2abfcaf889e6c038b9d5"
DIM=6


@dataclass
class Trace:
    k:int
    r:int
    mass:int
    moments:np.ndarray
    depth:np.ndarray
    parents:np.ndarray
    work:np.ndarray
    correct:np.ndarray
    leaves:int

    @property
    def key(self):
        return f"{self.k:02}-{self.r:02}"


def graph_trace(proof):
    k,r,cols=proof["k"],proof["r"],proof["columns"]
    n=len(cols)
    mass=proof["ceiling"]-2*r
    edges=[mass*r**i for i in range(n)]
    moments=[]
    parents=[]
    depths=[]
    good=[]
    work=[]
    visits=[0]*n
    def build(index,values,started,parent):
        if index==n:
            if not started or not values[-n]:
                return 1,0
            x=values[n:n+r+1]
            total=sum(map(abs,x))
            difference=sum(i*abs(v) for i,v in enumerate(x))//r-total//2
            return 1,int(total+2*abs(difference)<=mass)
        visits[index]+=1
        new_parent=parent
        if index>=2:
            new_parent=len(moments)
            moments.append([values[j]/edges[j] for j in range(index)]+[0.]*(DIM-index))
            depths.append(index)
            parents.append(parent)
            good.append(0)
            work.append(0)
        col=cols[index]
        lo=-((edges[index]+values[index])//col[index])
        hi=(edges[index]-values[index])//col[index]
        tasks=0
        feasible=0
        for v in range(lo if started else max(0,lo),hi+1):
            next_values=[x+v*y for x,y in zip(values,col)] if v else values
            total,accepted=build(index+1,next_values,started or bool(v),new_parent)
            tasks+=total
            feasible+=accepted
        if index>=2:
            work[new_parent]=tasks
            good[new_parent]=feasible
        return tasks,feasible
    leaves,accepted=build(0,[0]*len(cols[0]),False,-1)
    check((visits,leaves,accepted)==(proof["visits"],proof["leaves"],proof["accepted"]),
          "different graph trace")
    return Trace(k,r,mass,np.array(moments).reshape(-1,DIM),np.array(depths,dtype=np.int64),
                 np.array(parents,dtype=np.int64),np.array(work,dtype=np.int64),
                 np.array(good,dtype=np.int64),leaves)


def histories(path=Path("results/scan-bound.json")):
    box=json.loads(path.read_bytes())
    for k in range(2,15):
        for proof in box["entries"][str(k)]["proof"]:
            if "columns" in proof:
                yield graph_trace(proof)


def directions(r,d):
    """One column per input bin. No training labels enter this set."""
    return np.array(tests(d-1,r),dtype=np.float64)/r**np.arange(d,dtype=np.float64)[:,None]


def digest(trace):
    h=sha256()
    for x in (trace.moments,trace.depth,trace.parents,trace.work,trace.correct):
        h.update(x.tobytes())
    return dict(k=trace.k,r=trace.r,prefixes=len(trace.work),leaves=trace.leaves,
                can_train=int(((trace.work>0)&(trace.correct==0)).sum()),
                valid_prefixes=int((trace.correct>0).sum()),sha256=h.hexdigest())


if __name__=="__main__":
    from collections import Counter
    by=Counter()
    for trace in histories():
        eligible=(trace.work>0)&(trace.correct==0)
        by[trace.k]+=int(eligible.sum())
        if trace.r-trace.k>=5 or trace.leaves>=50:
            print(trace.key,trace.leaves,"train",dict(Counter(trace.depth[eligible].tolist())),flush=True)
    print("eligible",dict(by),sum(by.values()))
