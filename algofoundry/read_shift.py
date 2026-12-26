"""Transfer bounds for all empirical optima at registered source gaps.

For the old library the rule set on the target is fixed. Search over
all thresholds and source-optimal suffixes. For the enlarged libraries,
a lower bound gives every competitor a hindsight choice between either
of its two compulsory second readings, then unlimited adaptive choices.
"""
from bisect import bisect_left
from .convex import require
from .readout import COUNT


def lower(supports):
    """The first read is 11. After it only 2 and 3 may come second."""
    root=1<<11
    if root in supports:
        return 1
    return min(((root|(1<<j)|h).bit_count() for j in (2,3) for h in supports),default=COUNT)


class Counts:
    def __init__(self,rows,d):
        self.d=d
        self.levels=sorted(set(v for v,h,n in rows))
        keys={}
        for v,h,n in rows:
            require(type(n) is int and n>0,"positive integral masses required")
            keys.setdefault(n,[]).append((v,h))
        self.groups=[]
        for n,records in sorted(keys.items()):
            records.sort(key=lambda q:q[0])
            hit=[0]*(1<<d)
            for k,(_,witness) in enumerate(records):
                for m in witness:
                    require(type(m) is int and 0<m<1<<d,"proof support")
                    hit[m]|=1<<k
            for i in range(d):
                bit=1<<i
                for j in range(bit,1<<d):
                    if j&bit:
                        hit[j]|=hit[j^bit]
            self.groups.append((n,[x for x,h in records],hit))

    def cost(self,cut,right):
        charge=[0]*(1<<self.d)
        for n,values,masks in self.groups:
            left=bisect_left(values,cut+1)
            window=(1<<left)-1
            if right:
                window^=(1<<len(values))-1
            for i,resolved in enumerate(masks):
                charge[i]+=n*(window&~resolved).bit_count()
        return charge


def interval_price(train,test,first=2):
    """A longest and shortest path inside the DAG of optimal training suffixes."""
    last=len(train)-1
    require(last==len(test)-1 and last&(last+1)==0 and 1<<first<=last,"incorrect masks")
    cost={last:(0,0,0)}
    for i in range(last-1,(1<<first)-1,-1):
        if not i>>first&1:
            continue
        nxt=[cost[i|1<<j] for j in range(last.bit_length()) if not (i>>j&1)]
        best=min(w[0] for w in nxt)
        low=min(w[1] for w in nxt if w[0]==best)
        high=max(w[2] for w in nxt if w[0]==best)
        cost[i]=best+train[i],low+test[i],high+test[i]
    a,b,c=cost[1<<first]
    return a+train[0],b+test[0],c+test[0]


def extremes(source,target,gaps,goal,first=2,d=COUNT):
    """Given a complete independent list of training-optimal gaps, split
    only at target levels that change at least one branch assignment."""
    train,test=Counts(source,d),Counts(target,d)
    results=[]
    for lo,hi in gaps:
        require(lo<=hi and not any(lo<k<=hi for k in train.levels),"not a training gap")
        orders=[train.cost(lo,side) for side in (False,True)]
        for cut in [lo,*(z for z in test.levels if lo<z<=hi)]:
            pairs=[interval_price(orders[int(side)],test.cost(cut,side),first) for side in (False,True)]
            a,b,c=map(sum,zip(*pairs))
            require(a==goal,"not an optimal gap")
            results.append([cut,b,c])
    return dict(best=min(x for cut,x,y in results),worst=max(y for cut,x,y in results),partitions=results)
