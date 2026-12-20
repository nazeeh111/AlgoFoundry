"""Analytic and iterative controls for valid partial-moment tests."""
import numpy as np
from .guard import quantize,propose
from .scan import check


def project(y,grid,rounds):
    """Frank-Wolfe towards the symmetric moment hull.

    Every step gets an additional support query. The first numerically
    successful rounded direction can stop the search. The common exact
    checker makes the only decision that affects the enumeration.
    """
    proposals=quantize(y)
    residual=y.copy()
    alive=np.arange(len(y))
    extra=0
    for _ in range(rounds):
        if not len(alive):
            break
        candidates=proposals[alive]
        lhs=np.sum(candidates*y[alive],axis=1)
        rhs=np.max(np.abs(candidates@grid),axis=1)
        keep=np.abs(lhs)<=rhs+1.e-8
        extra+=len(alive)
        alive=alive[keep]
        residual=residual[keep]
        if not len(alive):
            break
        # Linear minimization over all signed nodes of the grid.
        value=residual@grid
        extra+=len(alive)
        index=np.argmax(np.abs(value),axis=1)
        sign=np.where(value[np.arange(len(alive)),index]<0,-1.,1.)
        to=grid[:,index].T*sign[:,None]
        step=to-y[alive]+residual
        amount=np.sum(residual*step,axis=1)/np.maximum(np.sum(step*step,axis=1),1.e-30)
        residual-=step*np.clip(amount,0.,1.)[:,None]
        proposals[alive]=quantize(residual)
    return proposals,extra


def predict(actor,x,points):
    if isinstance(actor,dict):
        return propose(actor,x),0
    if actor=="radial":
        return quantize(x),0
    if actor=="orthogonal":
        # Diagonal inverse Gram for Chebyshev measure, up to a common factor.
        z=x.copy()
        z[:,0]*=.5
        return quantize(z),0
    if actor=="gram":
        gram=points@points.T
        return quantize(x@np.linalg.inv(gram)),0
    if actor in ("lobatto","smooth"):
        # Interpolate the signs of a representation on d extremal nodes.
        d=x.shape[1]
        v=np.arange(d)
        inv=np.linalg.inv(np.cos(np.pi*np.outer(v,v)/(d-1)))
        coords=x@inv.T
        signs=np.sign(np.round(coords,decimals=13)) if actor=="lobatto" else np.tanh(d*coords)
        return quantize(signs@inv),0
    if actor.startswith("fw"):
        return project(x,points,int(actor[2:]))
    raise ValueError("unknown policy")


def development_cost(traces,actor):
    from .guard_source import directions
    total=kept=work=0
    for trace in traces:
        total+=trace.leaves
        kept+=trace.leaves
        if not len(trace.depth):
            continue
        flags=np.zeros(len(trace.depth),dtype=bool)
        for d in sorted(set(trace.depth)):
            index=np.flatnonzero(trace.depth==d)
            g=directions(trace.r,d)
            y=trace.moments[index,:d]
            v,_=predict(actor,y,g)
            lhs=np.abs(np.sum(y*v,axis=1))
            rhs=np.max(np.abs(v@g),axis=1)
            flags[index]=lhs>rhs+1.e-8
        check(not np.any(flags&(trace.correct>0)),"unsafe approximate decision")
        for j,i in enumerate(trace.parents):
            if i>=0 and flags[i]:
                flags[j]=True
            else:
                work+=1
                if flags[j]:
                    kept-=int(trace.work[j])
    return dict(leaves=total,remaining=kept,inspected=work)


class Memory:
    """Nearest normalized source row, labelled by a 64-round optimizer.

    Rounded query keys allow exact distance comparisons in float64.
    The absolute dot product accounts for global reversal of sign.
    """
    def __init__(self,traces):
        from .guard_source import directions
        self.index={}
        self.preparation=0
        for d in range(2,7):
            table=[]
            for t in traces:
                keep=(t.depth==d)&(t.work>0)&(t.correct==0)&np.any(t.moments,axis=1)
                x=t.moments[keep,:d]
                if len(x):
                    v,queries=project(x,directions(t.r,d),64)
                    self.preparation+=queries
                    table.append((x,v))
            if table:
                x,v=(np.concatenate(a) for a in zip(*table))
                nodes=self.keys(x)
                norms=np.sum(nodes**2,axis=1)
                self.index[d]=(nodes,norms,v)

    @staticmethod
    def keys(a):
        check(np.max(np.abs(a),initial=0.)<=1.0000001,"key outside unit cube")
        return np.rint(a*1_000_000.)

    def lookup(self,x):
        d=x.shape[1]
        if d not in self.index or not len(x):
            return quantize(x),0,0
        nodes,norms,v=self.index[d]
        hits=0
        proposals=np.empty_like(x,dtype=np.int64)
        for j in range(0,len(x),512):
            q=self.keys(x[j:j+512])
            dist=q@nodes.T
            np.abs(dist,out=dist)
            dist*=-2.
            dist+=norms
            choice=np.argmin(dist,axis=1)
            hits+=int(np.sum(dist[np.arange(len(q)),choice]+np.sum(q*q,axis=1)==0))
            proposals[j:j+len(q)]=v[choice]
        return proposals,len(x)*len(nodes),hits
