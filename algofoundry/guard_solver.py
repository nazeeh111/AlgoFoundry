"""Exact interval enumeration with optional certified cuts on incomplete states."""
from base64 import b64encode
from dataclasses import dataclass
from math import prod
import numpy as np
from .scan import check
from .guard import grid,decide
from .guard_cases import chart
from .guard_controls import predict,Memory

I=np.int64
STEP=16384


def peak(a):
    if not a.size:
        return 0
    return max(abs(int(a.min())),abs(int(a.max())))


def intervals(states,col,j,task,started):
    b=int(col[j])
    limit=task.mass*task.r**j
    check(0<b<2**62 and limit+peak(states[:,j])<2**61,"interval overflow")
    low=-((limit+states[:,j])//b)
    if task.graph:
        low=np.where(started,low,np.maximum(low,0))
    high=(limit-states[:,j])//b
    return low,high


def safety(states,col,low,high):
    scale=max(peak(low),peak(high))
    check(peak(states)+scale*peak(col)<2**62,"unsafe expansion")


def values(states,j,task):
    scale=np.asarray([task.r**(j-1-i) for i in range(j)],dtype=I)
    check(all(peak(states[:,i])<=task.mass*task.r**i for i in range(j))
          and task.mass*task.r**(j-1)<2**62,"invalid fixed coordinate")
    return states[:,:j]*scale


def measure(absolute,task):
    if not task.graph:
        return absolute.sum(axis=1)
    # Both weighted budgets have the same bound. This avoids division.
    idx=np.arange(task.r+1,dtype=I)
    return 2*np.maximum(absolute@idx,absolute@(task.r-idx))


def narrow(task,states,col,low,high,n):
    """A stronger terminal solver, charged separately for endpoint evaluations.

    For a convex violation f at an endpoint, moving inward by t improves
    f by at most -t times the inward directional derivative there.
    """
    total=0
    r=task.r
    cap=task.mass*(r if task.graph else 1)
    a=states[:,n:-1]
    b=col[n:-1]
    size=peak(a)+max(peak(low),peak(high))*peak(b)
    check(max(size,peak(b))*2*r*(r+1)<2**61,"subgradient overflow")
    idx=np.arange(r+1,dtype=I)
    for left in (True,False):
        edge=low if left else high
        step=b if left else -b
        active=np.flatnonzero(low<=high)
        while len(active):
            x=a[active]+edge[active,None]*b
            total+=len(active)
            u=np.abs(x)
            slope=np.where(x==0,np.abs(step),np.sign(x)*step)
            if task.graph:
                p,q=2*(u@idx),2*(u@(r-idx))
                dp,dq=2*(slope@idx),2*(slope@(r-idx))
                derivative=np.where(p>q,dp,np.where(p<q,dq,np.maximum(dp,dq)))
                value=np.maximum(p,q)
            else:
                value=u.sum(axis=1)
                derivative=slope.sum(axis=1)
            outside=value>cap
            dead=active[outside&(derivative>=0)]
            high[dead]=low[dead]-1
            move=outside&(derivative<0)
            active=active[move]
            distance=-((cap-value[move])//(-derivative[move]))
            distance=np.minimum(distance,high[active]-low[active]+1)
            edge[active]+=distance if left else -distance
            active=active[low[active]<=high[active]]
    return total


def complete(task,states,col,low,counts,n,history):
    """Evaluate all remaining complete vectors, in traversal order, by chunks."""
    r=task.r
    cap=task.mass*(r if task.graph else 1)
    end=np.cumsum(counts)
    x0=states[:,n:-1]
    dx=col[n:-1]
    maximum=max(peak(low),peak(low+counts-1))
    check((peak(x0)+maximum*peak(dx))*2*r*(r+1)<2**62,"terminal cost overflow")
    programs=[]
    parents=[]
    total=int(end[-1]) if len(end) else 0
    for start in range(0,total,STEP):
        labels=np.arange(start,min(total,start+STEP),dtype=I)
        ids=np.searchsorted(end,labels,side="right")
        ts=(labels-end[ids])+counts[ids]+low[ids]
        out=x0[ids]+ts[:,None]*dx
        ok=measure(np.abs(out),task)<=cap
        if task.graph:
            ok&=(states[ids,-1]+ts*col[-1])!=0
        if np.any(ok):
            programs.extend(out[ok].tolist())
            if history:
                parents.extend(ids[ok].tolist())
    return programs,np.asarray(parents,dtype=I)


@dataclass
class Layer:
    parent:np.ndarray
    table:np.ndarray


def cut(task,actor,table):
    d=table.shape[1]
    points=grid(task.r,d)
    unit=task.r**(d-1)
    # Floats are confined to the heuristic. The final inequality uses integers.
    raw=table/(task.mass*unit)
    hits=distances=extra=0
    if isinstance(actor,Memory):
        v,distances,hits=actor.lookup(raw)
    else:
        v,extra=predict(actor,raw,points/unit)
    return decide(v,table,points,task.mass),extra,distances,hits


def record(j,prune,extra,distances,hits):
    return dict(depth=j,tried=len(prune),rejected=int(prune.sum()),extra=int(extra),
                distances=distances,hits=hits,
                reject_bits=b64encode(np.packbits(prune,bitorder="little").tobytes()).decode())


def summary(records,leaves,visits):
    return dict(leaves=leaves,visits=visits,layers=records,
                proposals=sum(z["tried"] for z in records),
                extra=sum(z["extra"] for z in records))


def solve(task,actor=None,history=False,terminal=False):
    """Run a complete fresh search. Only the unguarded run can retain history."""
    check(not history or (actor is None and not terminal),"invalid replay source")
    offset,cols=chart(task)
    n=len(cols)
    check(1<=n<=7 and 1<=task.mass<=2**25 and 2<=task.k<=task.r<=30,"chart bounds")
    limits=[1+2*task.mass*task.r**j//cols[j][j] for j in range(n)]
    check(prod(limits)<=30_000_000 and prod(limits[:-1])<=300_000,"resource ceiling")
    states=np.asarray([offset],dtype=I)
    started=np.array([False])
    parent=np.zeros(1,dtype=I)
    layers=[]
    records=[]
    visits=[]
    endpoints=0
    for j,column in enumerate(cols):
        col=np.asarray(column,dtype=I)
        visits.append(len(states))
        if history:
            layers.append(Layer(parent,values(states,j,task) if j>=2 else None))
        if j>=2 and actor is not None and len(states):
            prune,extra,dist,hits=cut(task,actor,values(states,j,task))
            records.append(record(j,prune,extra,dist,hits))
            states=states[~prune]
            started=started[~prune]
        low,high=intervals(states,col,j,task,started)
        safety(states,col,low,high)
        if j+1==n and terminal and len(states):
            endpoints=narrow(task,states,col,low,high,n)
        counts=np.maximum(high-low+1,0)
        check(int(counts.max(initial=0))<=limits[j],"branch count")
        if j+1==n:
            programs,accepted=complete(task,states,col,low,counts,n,history)
            break
        parent=np.repeat(np.arange(len(states),dtype=I),counts)
        first=np.cumsum(counts)-counts
        t=low[parent]+(np.arange(len(parent),dtype=I)-first[parent])
        started=started[parent]|(t!=0)
        states=states[parent]+t[:,None]*col
    row=summary(records,int(counts.sum()),visits)
    row["endpoints"]=endpoints
    row["charged"]=row["leaves"]+endpoints
    transcript=(layers,counts,accepted) if history else None
    return row,programs,transcript


def replay(task,actor,history):
    """Apply only reached tests. Membership of every unguarded success is checked."""
    layers,counts,accepted=history
    alive=np.ones(1,dtype=bool)
    visits=[]
    records=[]
    for j,layer in enumerate(layers):
        alive=alive[layer.parent]
        visits.append(int(alive.sum()))
        if j<2 or not visits[-1]:
            continue
        prune,extra,dist,hits=cut(task,actor,layer.table[alive])
        records.append(record(j,prune,extra,dist,hits))
        alive[alive]=~prune
    check(alive[accepted].all(),"a feasible object was lost")
    row=summary(records,int(counts[alive].sum()),visits)
    row["endpoints"]=0
    row["charged"]=row["leaves"]
    return row
