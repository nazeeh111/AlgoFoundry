"""Train a ranking program from leaves in discarded subtrees.

Record the experiment once at task admission. Later fits may request
more prices in order to certify an update. These additional outcomes
do not enter the direction learner.
"""
from dataclasses import dataclass
from itertools import combinations
from math import isfinite
import numpy as np

from .frontier import (DIM,INITIAL,SCALE,Ranker,candidates,children,fit,
                       reduce_score)
from .two_attempts import dot,require


@dataclass(frozen=True,slots=True)
class Pair:
    last: bool
    delta: tuple
    bit: int
    cost: float


def rollout(tree,model):
    """Witness every contestant at every comparison.

    The leaf under a contestant follows the locally better child, even
    if both children are discarded together. Charge each distinct leaf
    only once. Return a compact audit record and all pair differences.
    """
    trace=[]
    candidates(tree,model,trace)
    end={}
    def descend(i):
        if i not in end:
            if i>=1<<tree.h:
                end[i]=i
            else:
                weights=model.finish if i>=1<<(tree.h-1) else model.keep
                child=min(children((i,)),key=lambda j:(dot(tree.observe(j),weights),j))
                end[i]=descend(child)
        return end[i]

    log=[]
    rows=[]
    required=set()
    for last,moves,winners in trace:
        # Terminal children and the two discarded subtrees from every
        # preceding four-way comparison partition the candidate leaves.
        for i in moves:
            if last or i not in winners:
                required.add(descend(i))
    require(len(required)==2*tree.h,"incomplete rollout")
    outcome={i:tree.price(i) for i in sorted(required)}
    for last,moves,winners in trace:
        if len(moves)==2 and not last:
            continue
        picked=[descend(i) for i in moves]
        log.append(dict(nodes=moves,winners=winners,witness=picked))
        for i,j in combinations(moves,2):
            a=outcome[descend(i)]
            b=outcome[descend(j)]
            delta=tuple(v-w for v,w in zip(tree.observe(i),tree.observe(j),strict=True))
            require(isfinite(a.loss) and isfinite(b.loss) and min(a.loss,b.loss)>=0,"invalid loss")
            cost=a.loss/(1+a.loss)-b.loss/(1+b.loss)
            rows.append(Pair(last,delta,int(b.success)-int(a.success),cost))
    return log,rows


def regress(rows,labels,base,penalty=.01):
    """Weighted pairwise logistic loss, L2 penalty, rounded L1 direction."""
    nonzero=[i for i,y in enumerate(labels) if y]
    if not nonzero:
        return base,0
    x=np.asarray([rows[i].delta for i in nonzero],dtype=np.float64)/SCALE
    gap=np.asarray([labels[i] for i in nonzero],dtype=np.float64)
    y=(gap>0).astype(float)
    weight=abs(gap)
    w=np.zeros(DIM)
    for _ in range(12):
        p=1/(1+np.exp(np.clip(-(x@w),-32,32)))
        delta=np.linalg.solve((x.T*(weight*p*(1-p)))@x+penalty*np.eye(DIM),
                              x.T@(weight*(y-p))-w*penalty)
        w+=delta
        if abs(delta).max()<1.e-7:
            break
    require(np.isfinite(w).all(),"unstable regression")
    mass=abs(w).sum()
    if mass==0:
        return base,len(nonzero)
    return reduce_score(tuple(np.rint(1_000_000*w/mass).astype(np.int64).tolist())),len(nonzero)


def direction(examples,variant="mixed"):
    """A direction is fitted before the first interpolation query."""
    require(variant in ("mixed","binary","continuous","reverse","pooled","inverted","shared"),"unknown objective")
    vectors=[]
    size=[]
    for last in (False,True):
        rows=[r for r in examples if r.last==last or variant in ("pooled","shared")]
        def target(r):
            if variant in ("binary","shared","inverted"):
                return -r.bit if variant=="inverted" else r.bit
            if variant=="continuous":
                return r.cost
            return (-1 if variant=="reverse" else 1)*(r.bit+r.cost)
        v,n=regress(rows,list(map(target,rows)),INITIAL.keep)
        vectors.append(v)
        size.append(n)
    return Ranker(*vectors),size


def step(trees,rows,model,batch,variant="mixed",direct=False):
    """Admit one cohort. Previous cohorts retain their original evidence."""
    receipts=[]
    for tree in batch:
        history,examples=rollout(tree,model)
        receipts.append(history)
        rows.extend(examples)
    trees.extend(batch)
    new,n=direction(rows,variant)
    if direct:
        chosen,report=new,None
    else:
        chosen,report=fit(trees,model,new)
    return chosen,dict(admission=receipts,pairs=n,update=new.export(),
                       certificate=report,chosen=chosen.export())
