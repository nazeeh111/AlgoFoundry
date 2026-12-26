"""How far can memorization improve an order?

Construct a program with an arbitrary number of intervals of the first
observation. Each interval uses one full order with early exit. Certify
it against *any* decision tree routing on previously acquired readings.
A failed lower-bound match is inconclusive and explicitly reported.
"""
from bisect import bisect_left
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache

from .query_order import bit_indices,require


def cost(hits,bought,d):
    return min(((m|bought).bit_count() for m in hits),default=d)


@dataclass(frozen=True)
class Memory:
    first:int
    cuts:tuple
    orders:tuple

    def __post_init__(self):
        require(len(self.orders)==len(self.cuts)+1 and
                all(type(u) is int for u in self.cuts) and tuple(sorted(set(self.cuts)))==self.cuts,
                "unordered or wrong number of thresholds")
        n=len(self.orders[0])
        require(n>=2 and type(self.first) is int and all(z[0]==self.first and
                all(type(i) is int for i in z) and sorted(z)==list(range(n)) for z in self.orders),
                "a common first reading and permutations are required")

    def order(self,x):
        return self.orders[bisect_left(self.cuts,x[self.first])]

    def export(self):
        return dict(first=self.first,cuts=list(self.cuts),orders=[list(seq) for seq in self.orders])

    @classmethod
    def load(cls,obj):
        require(set(obj)=={"first","cuts","orders"},"unexpected memory attributes")
        return cls(obj["first"],tuple(obj["cuts"]),tuple(tuple(s) for s in obj["orders"]))


def suffix(hits,second_mask,d):
    """Can a single permutation attain every row's conditional lower bound?

    After the first two indices, row r must contain a whole proof by its
    individual earliest possible stopping time. Deadlines equal to d
    hold automatically and impose no restrictions.
    """
    targets=defaultdict(list)
    for h in hits:
        t=cost(h,second_mask,d)
        if 2<t<d:
            targets[t].append(h)
    last=max(targets,default=2)
    all_items=(1<<d)-1
    @lru_cache(maxsize=None)
    def solve(mask):
        size=mask.bit_count()
        for options in targets.get(size,()):
            if not any(m&mask==m for m in options):
                return None
        if size==last:
            return tuple(bit_indices(all_items^mask))
        for j in bit_indices(all_items^mask):
            z=solve(mask|1<<j)
            if z is not None:
                return (j,*z)
        return None
    return solve(second_mask)


def price(seq,h,d):
    paid=0
    for i,j in enumerate(seq,1):
        paid|=1<<j
        if any(paid&k==k for k in h):
            return i
    return d


def synthesize(examples):
    require(examples,"empty data")
    d=len(examples[0][0])
    require(2<=d<=16 and all(len(x)==d and all(type(y) is int for y in x) and
                all(type(m) is int and 0<m<1<<d and m.bit_count()>=2 for m in h)
                for x,h in examples),"invalid example or one-read proof")
    lower=[sum(cost(h,1<<j,d) for _,h in examples) for j in range(d)]
    root=min(range(d),key=lower.__getitem__)
    groups=defaultdict(list)
    for r,(x,h) in enumerate(examples):
        groups[x[root]].append(r)
    bins=sorted(groups)
    gaps=[]
    bound=0
    menu={}
    for val,ids in groups.items():
        costs={k:sum(cost(examples[j][1],(1<<root)|(1<<k),d) for j in ids)
               for k in range(d) if k!=root}
        total=min(costs.values())
        bound+=total
        one=sum(cost(examples[j][1],1<<root,d) for j in ids)
        if total>one:
            gaps.append(dict(value=val,indices=ids,minimum=total,one=one))
        menu[val]=frozenset(k for k,c in costs.items() if c==total)
    report=dict(first_lower=lower,first=root,second_lower=bound,distinct=len(bins),
                extra=sorted(gaps,key=lambda z:z["value"]),exact=False)
    if min(v for j,v in enumerate(lower) if j!=root)<=bound:
        return report

    def fit(values):
        possible=frozenset.intersection(*(menu[v] for v in values))
        if not possible:
            return None
        rows=[examples[j][1] for v in values for j in groups[v]]
        for k in sorted(possible):
            tail=suffix(rows,(1<<root)|(1<<k),d)
            if tail is not None:
                return (root,k,*tail)
        return None

    # Feasibility is hereditary. The first impossible extension of
    # each block forces a threshold on a disjoint set of gaps.
    start=0
    orders=[]
    cuts=[]
    ranges=[]
    while start<len(bins):
        end=start+1
        accepted=fit(bins[start:end])
        if accepted is None:
            report.update(inconclusive=bins[start])
            return report
        while end<len(bins):
            option=fit(bins[start:end+1])
            if option is None:
                break
            accepted=option
            end+=1
        ranges.append([start,end])
        orders.append(accepted)
        if end<len(bins):
            cuts.append((bins[end-1]+bins[end])//2)
        start=end
    w=Memory(root,tuple(cuts),tuple(orders))
    require(sum(price(w.order(x),h,d) for x,h in examples)==bound,"unsound construction")
    report.update(exact=True,minimum_cuts=len(cuts),ranges=ranges,program=w.export())
    return report
