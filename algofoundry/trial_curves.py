"""Train an experiment order by its exact cost of certifying the fitted algorithm.

The training compiler sees historical outcomes. The online experiment
selector in trial_priority.contest has no access to this module.
"""
from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256

from .center_fit import pair
from .small_fit import SmallFit
from .trial_priority import descriptors,dot
from .two_attempts import require


@dataclass(frozen=True)
class Offer:
    failures:tuple
    successes:tuple
    value:int
    guide:object


def curve(changes,left,right):
    """Integrate signed endpoint events into inclusive constant segments."""
    total=0
    start=left
    for pos,diff in sorted(changes.items()):
        require(left<=pos<=right+1,"event outside domain")
        if not diff:
            continue
        if start<pos:
            yield start,pos-1,total
        total+=diff
        start=pos
    require(total==0 and start==right+1,"unbalanced nonempty sweep")


def interval(changes,left,right,amount=1):
    if left<=right:
        changes[left]+=amount
        changes[right+1]-=amount


class TrainingEpisode:
    """Index search states only by the set of failed experiments."""

    def __init__(self,rows,labels,seed):
        self.rows=rows
        self.fit=SmallFit(rows)
        self.cache={}
        self.vectors={}
        self.rank={}
        self.bad=set()
        for i,(r,observed) in enumerate(zip(rows,labels,strict=True)):
            for j,(x,answer) in enumerate(zip(descriptors(r),observed,strict=True)):
                require(type(answer) is bool,"historical answer")
                self.vectors[i,j]=x
                key=sha256(f"{seed}/tie/{i}/{j}".encode()).digest()
                self.rank[i,j]=(key,i,j)
                if answer:
                    self.bad.add((i,j))

    def offer(self,state):
        if state in self.cache:
            return self.cache[state]
        value,guide=self.fit.solve(state)
        fail,passed=[],[]
        for i,r in enumerate(self.rows):
            for j in pair(r,guide.select(r["features"])):
                if (i,j) not in state:
                    (fail if (i,j) in self.bad else passed).append((i,j))
                    break
        found=Offer(tuple(fail),tuple(passed),value,guide)
        self.cache[state]=found
        return found

    def changes(self,base,direction,left,right):
        """Total queries for weights base + t * direction on every integer t.

        A failure trace is constant until the preferred *failure*
        changes. For a fixed trace the ticks at which any one passing
        trial stays unqueried form a single interval, possibly empty.
        """
        require(left<=right,"empty domain")
        offset={key:dot(row,base) for key,row in self.vectors.items()}
        slope={key:dot(row,direction) for key,row in self.vectors.items()}
        def before(a,b):
            # a outranks b iff p*t >= q, including the deterministic tie.
            return slope[a]-slope[b],offset[b]-offset[a]+int(self.rank[a]>self.rank[b])
        events=defaultdict(int)
        counts=dict(traces=0,offers=0,ever_passed=0,intervals=0)
        start=left
        while start<=right:
            high=right
            state=frozenset()
            # Intersect the half-lines "best rejection outranks success".
            unqueried={}
            while True:
                node=self.offer(state)
                counts["offers"]+=1
                if not node.failures:
                    for key in node.successes:
                        unqueried[key]=(1,0)
                    break
                a=min(node.failures,key=lambda k:(-offset[k]-start*slope[k],self.rank[k]))
                for b in node.failures:
                    if a!=b:
                        p,q=before(a,b)
                        if p<0:
                            high=min(high,q//p)
                require(start<=high,"inconsistent trace boundary")
                for b in node.successes:
                    u,v=unqueried.get(b,(start,right))
                    if u<=v:
                        p,q=before(a,b)
                        if p>0:
                            u=max(u,-((-q)//p))
                        elif p<0:
                            v=min(v,q//p)
                        elif q>0:
                            u,v=1,0
                        unqueried[b]=(u,v)
                state=state|{a}
            interval(events,start,high,len(state)+len(unqueried))
            for u,v in unqueried.values():
                if u<=min(v,high):
                    interval(events,u,min(v,high),-1)
                    counts["intervals"]+=1
            counts["traces"]+=1
            counts["ever_passed"]+=len(unqueried)
            start=high+1
        return events,counts
