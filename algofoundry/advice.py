"""Use a learned risk model to request trials for an exact two-attempt fit.

Scores are used only in choosing which candidate and which labels to try.
Only explicit oracle replies can alter the certified loss and tie counts.
"""
from heapq import heappush,heappop
from dataclasses import replace
from math import exp

from .anticipate import PrefixModel
from .close_deletions import close
from .experiment_design import features
from .trace_fit import Box,encode,minimum,windows,winners,value
from .two_attempts import UNITS,require

M=10000


class World:
    """All potential path pairs, before the first observation."""
    def __init__(self,task,segment):
        h=task.h
        self.top=segment.top
        self.catalog={}
        self.regions=[]
        self.summaries={}
        self.costs={}
        self.original=task
        model=PrefixModel(h,task.split,segment)
        def path(x,flip):
            p=()
            for j in range(h):
                z=value(segment.branch(task.split(p)),x,self.top)>0
                p+=(int(z!=(j==flip)),)
            if p not in self.catalog:
                record=model.predict(p,False)
                self.catalog[p]=record
                self.summaries[p]=features(task,p)
                self.costs[p]=task.split(p[:-1]).costs[p[-1]]
            return self.catalog[p]
        x=0
        while x<=self.top:
            first=path(x,None)
            (a,b),_=windows(first,self.top)
            require(a==x,"incomplete response map")
            for j,(c,d) in winners(first.repair,self.top).items():
                left=x
                while left<=b:
                    other=path(left,j)
                    _,parts=windows(other,self.top)
                    end,=[y for k,u,y in parts if k==j and u<=left<=y]
                    last=min(end,b)
                    self.regions.append((left,last,c,d,first.path,other.path))
                    left=last+1
            x=b+1
        require(not task.log and not task.feedback and not task.submissions,"pretrial lookahead")
        require(sum((b-a+1)*(d-c+1) for a,b,c,d,_,_ in self.regions)==(self.top+1)**2,
                "incomplete policy map")

    def paths(self,x,y):
        for a,b,c,d,p,q in self.regions:
            if a<=x<=b and c<=y<=d:
                return p,q
        raise ValueError("uncovered point")

    def scores(self,method,w=None):
        def predict(path):
            row=self.summaries[path]
            if method=="learned":
                z=sum(a*b for a,b in zip(row,w,strict=True))/(UNITS**2)
            elif method=="constant":
                z=0.
            else:
                c=self.costs[path]
                risk={"next":c[9],"extrapolate":2*c[9]-c[10],"residual":c[0]}[method]
                z=8*(float(risk)-1.)
            return round(M/(1+exp(max(-30,min(30,-z)))))
        return {p:predict(p) for p in self.catalog}


def proposal(worlds,priors):
    # Expected loss if failures were independent with these probabilities.
    def projected():
        for t,rates in zip(worlds,priors,strict=True):
            for a,b,c,d,p,q in t.regions:
                yield Box(a,b,c,d,rates[p]*(M+rates[q]),0)
    fit=minimum(projected(),worlds[0].top)
    return fit.x,fit.y


def learn(worlds,priors,start=None,resolve=True,order="risk"):
    Q=worlds[0].top
    seed=proposal(worlds,priors) if start is None else start
    books=[{} for _ in worlds]
    groups=[[] for _ in worlds]
    log=[]
    def request(i,p):
        t=worlds[i]
        if p not in books[i]:
            # The pricing operation. No terminal feedback enters the ranking.
            v=t.original.submit(p)
            trial=t.catalog[p]
            books[i][p]=replace(trial,success=True,repair=()) if v.success else trial
        return books[i][p]
    ceiling=2*len(books)
    while True:
        opt=minimum((b for g in groups for b in g),Q)
        if opt.least==len(books):
            break
        x,y=seed if not log else (opt.x,opt.y)
        pairs=[w.paths(x,y) for w in worlds]
        lower=opt.loss
        pool=[]
        changed=set()
        def offer(i):
            p,q=pairs[i]
            seen=books[i]
            if p in seen:
                if seen[p].success or q in seen:
                    return
                item=q
                risk=priors[i][q]
            else:
                item=p
                risk=priors[i][p]*(1+int(q in seen and not seen[q].success))
            if order=="risk":
                score=-risk
            elif order=="reverse":
                score=risk
            elif order=="recent":
                score=-sum(not r.success for r in seen.values())
            else:
                score=0
            heappush(pool,(score,i,item))
        for i in range(len(books)):
            offer(i)
        n=0
        while pool and lower<=ceiling:
            _,i,item=heappop(pool)
            p,q=pairs[i]
            r=request(i,item)
            n+=1
            changed.add(i)
            if not r.success:
                lower+=1
                if item==p and q in books[i]:
                    lower+=int(not books[i][q].success)
                elif item==p:
                    offer(i)
        require(n>0 and (not pool or lower>ceiling),"stale candidate")
        for i in changed:
            groups[i]=encode(books[i].values(),Q)
        if not pool:
            ceiling=min(ceiling,lower)
        log.append([x,y,n,opt.loss,lower,ceiling])
    before=sum(map(len,books))
    closed=[]
    if resolve:
        # close() owns its log mutations, so its iterator may not insert
        # into books. Return pre-priced records lazily and let it update.
        def reveal(i,x,y):
            t=worlds[i]
            for p in t.paths(x,y):
                r=books[i].get(p)
                if r is None:
                    trial=t.catalog[p]
                    v=t.original.submit(p)
                    r=replace(trial,success=True,repair=()) if v.success else trial
                yield r
                if r.success:
                    break
        fits,closed=close(books,reveal,Q)
        require(fits[0].loss==opt.loss and fits[0].chosen==(opt.x,opt.y),"different fit")
    return dict(optimum=opt._asdict(),initial=before,closed=sum(map(len,books)),
                history=log,extra=closed,labels=[["".join(map(str,p)) for p in b] for b in books])
