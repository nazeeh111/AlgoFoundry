"""Learn the order of stored measurements in a safe three-read program.

Each program tries a pair, then a triple, then all twelve. Every
program can ultimately use all proofs. Only the exit cost varies.
"""
from dataclasses import dataclass
from functools import lru_cache
from itertools import permutations
from math import ceil

import numpy as np

from .readout import COUNT,Q,supports,catalog,require

# (increment table, column). Use the "first" rather than "uniform" radius.
# At the final split one direction is the complete remaining innovation.
INDICES=((0,0),(0,17),(0,10),(0,9),(1,16),(1,18),(1,19),(1,20),
         (1,21),(1,22),(0,13),(0,12))
ERROR=10


def lookup(task,path):
    require(path and len(path)==task.h,"incomplete path")
    pair=task.split(path[:-1])
    c=path[-1]
    arrays=pair.costs[c],pair.raw[c]
    def read(i):
        g,k=INDICES[i]
        return round(Q*float(arrays[g][k]))
    return read


@lru_cache(maxsize=1)
def schema():
    return tuple((supports(r),tuple((i,w) for i,w in enumerate(r[:-1]) if w),r[-1])
                 for r in catalog())


def thresholds(reference,budget,error=ERROR):
    """Largest integer dot product for each proof, in units of 1/Q.

    The exact normalized value of each observation must be within
    error ticks of its recorded integer. Supply the reference and budget
    at the current gain as exact fractions.
    """
    from fractions import Fraction as F
    require(type(error) is int and error>=0 and budget>0,"invalid observation contract")
    k=(reference+budget).__floor__()
    edges=[F(Q*(k+j-reference),budget) for j in (0,1)]
    return tuple(ceil(-sign*edges[int(sign<0)])-1-error*sum(abs(w) for i,w in weights)
                 for mask,weights,sign in schema())


def labels(x,cuts):
    """The subsets that admit a proof. No target supplied."""
    answer=None
    pairs=set()
    triples=set()
    for (mask,terms,sign),bound in zip(schema(),cuts,strict=True):
        if sum(w*x[i] for i,w in terms)<=bound:
            require(answer is None or answer==(sign<0),"inconsistent certificates")
            answer=sign<0
            if mask.bit_count()==2:
                pairs.add(mask)
            if mask.bit_count()==3:
                triples.add(mask)
    return answer,tuple(sorted(pairs)),tuple(sorted(triples))


def mask(*indices):
    return sum(1<<i for i in indices)


@dataclass(frozen=True)
class Program:
    first:int
    cut:int
    low:tuple
    high:tuple

    def __post_init__(self):
        require(type(self.cut) is int,"invalid cut")
        for seq in (self.low,self.high):
            require(len(seq)==2 and len({self.first,*seq})==3 and
                    all(type(x) is int and 0<=x<COUNT for x in (self.first,*seq)),"invalid reads")

    def select(self,first):
        return self.low if first<=self.cut else self.high

    def export(self):
        return dict(first=self.first,cut=self.cut,low=list(self.low),high=list(self.high))

    @classmethod
    def load(cls,v):
        require(set(v)=={"first","cut","low","high"},"program format")
        return cls(v["first"],v["cut"],tuple(v["low"]),tuple(v["high"]))

    def cost(self,x,hits):
        _,pairs,triples=hits
        j,k=self.select(x[self.first])
        if mask(self.first,j) in pairs:
            return 2
        group=mask(self.first,j,k)
        if group in triples or any(b&group==b for b in pairs):
            return 3
        return COUNT

    def infer(self,read,cuts):
        """A call to read(i) buys one scalar. No unseen branch is opened."""
        i=self.first
        data={i:read(i)}
        j,k=self.select(data[i])
        data[j]=read(j)
        tested=0
        for stage,rows in enumerate(compiled(mask(i,j),mask(i,j,k))):
            if stage==1:
                data[k]=read(k)
            if stage==2:
                data.update((u,read(u)) for u in range(COUNT) if u not in data)
            for r in rows:
                _,terms,sign=schema()[r]
                tested+=1
                if sum(w*data[t] for t,w in terms)<=cuts[r]:
                    return sign<0,len(data),tested
        return None,len(data),tested


@lru_cache(maxsize=None)
def compiled(pair,triple):
    stages=[[],[],[]]
    for j,(m,weights,sign) in enumerate(schema()):
        stages[0 if m&pair==m else 1 if m&triple==m else 2].append(j)
    return tuple(tuple(a) for a in stages)


ANALYTIC=Program(2,Q,(11,3),(3,11))


def fit(contexts):
    """Exact empirical optimizers, with and without a conditional choice.

    Charge 2, 3, or 12 reads per observation. Sort by the first feature,
    then compute totals for both sides of every split by prefix sums.
    """
    n=len(contexts)
    require(n>0,"empty training set")
    x=np.array([q[0] for q in contexts],dtype=object)
    hit=np.zeros((1<<COUNT,n),dtype=bool)
    for j,(_,(_,pairs,triples)) in enumerate(contexts):
        for p in pairs:
            hit[p,j]=True
            for k in range(COUNT):
                hit[p|(1<<k),j]=True
        for p in triples:
            hit[p,j]=True
    best=[]
    straight=[]
    history=[]
    for i in range(COUNT):
        options=list(permutations([k for k in range(COUNT) if k!=i],2))
        two=np.array([mask(i,j) for j,k in options])
        three=np.array([mask(i,j,k) for j,k in options])
        price=2+(~hit[two]).astype(np.int32)+(COUNT-3)*(~hit[three]).astype(np.int32)
        totals=price.sum(axis=1)
        score,at=min((int(t),j) for j,t in enumerate(totals))
        straight.append((score,i,options[at]))
        order=np.argsort(x[:,i],kind="stable")
        v=x[order,i]
        active=np.nonzero(v[:-1]!=v[1:])[0]
        if not len(active):
            history.append([i,score,0,None])
            continue
        prefix=price[:,order].cumsum(axis=1)[:,active]
        suffix=totals[:,None]-prefix
        a,b=prefix.argmin(axis=0),suffix.argmin(axis=0)
        cost=prefix.min(axis=0)+suffix.min(axis=0)
        z=int(cost.argmin())
        split=int(active[z])
        cut=(int(v[split])+int(v[split+1]))//2
        best.append((int(cost[z]),i,cut,options[a[z]],options[b[z]]))
        history.append([i,score,len(active),int(cost[z])])
    value,i,actions=min(straight)
    fixed=Program(i,0,actions,actions)
    optimum=min(best,default=None)
    chosen=fixed if optimum is None or optimum[0]>=value else Program(*optimum[1:])
    trained=sum(chosen.cost(t,h) for t,h in contexts)
    require(trained==min([value]+[p[0] for p in best]),"program cost mismatch")
    return dict(examples=n,static=fixed.export(),adaptive=chosen.export(),read_counts=[value,trained],
                by_first=history)
