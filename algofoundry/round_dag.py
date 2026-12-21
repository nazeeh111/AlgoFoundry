"""Experiment on every reachable ordering of one small signal filter.

After a subset has been rounded to specific integers the conditional
mean and covariance are independent of the order. We therefore evaluate
each distinct partial assignment once. The teacher here is the cost of
a filter on the actual measurement model. There is no reference order.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
from math import factorial
from .rounding import features, frame
from .scan import check


@dataclass
class Diagram:
    root:int
    levels:dict
    terminals:tuple
    spec:object
    gain:int
    real:object
    limit:object
    evidence:dict

    @property
    def size(self):
        return sum(len(group) for group in self.levels.values())

    @property
    def arcs(self):
        return sum(n*len(group) for n,group in self.levels.items())


def collect(opt,gain,base=None,verify=False):
    """Return all terminal outcomes and only the consequential choices.

    Negative node codes point to distinct *costs*, including failures.
    Positive or zero codes reference decisions. Equivalent children may
    be contracted since their expected costs and derivatives coincide.
    """
    if base is None:
        base=frame(opt)
    spec=opt.spec
    size=spec.size
    cache={}
    counts=Counter()
    levels=defaultdict(list)
    costs={}
    output=[]
    digest=sha256()
    proof={}
    def walk(key,state):
        if key in cache:
            if verify:
                check(proof[key]==state,"noncommuting conditioning")
            return cache[key]
        if verify:
            proof[key]=state
        count=len(state.labels)
        counts[count]+=1
        if count==0:
            x=spec.construct(key,gain)
            cost=spec.test(x,gain)
            if cost not in costs:
                costs[cost]=-len(costs)-1
            code=costs[cost]
            output.append([list(key),cost])
            results=Counter({cost:1})
        else:
            following=[]
            results=Counter()
            for j,i in enumerate(state.labels):
                value,child=state.take(j)
                tag,pop=walk(key[:i]+(value,)+key[i+1:],child)
                results.update(pop)
                following.append(tag)
            if len(set(following))==1:
                code=following[0]
            else:
                code=sum(map(len,levels.values()))
                levels[count].append((code,features(state),tuple(following)))
            check(sum(results.values())==factorial(count),"order mass")
            digest.update(repr((key,state.labels,tuple(following),code)).encode("ascii"))
        cache[key]=(code,results)
        return cache[key]

    root,results=walk((None,)*size,base.at_gain(gain))
    costs_tuple=tuple(costs)
    threshold=opt.limit*gain
    evidence=dict(root=root,states=[counts[j] for j in range(size+1)],
                  retained=sum(map(len,levels.values())),outcomes=output,
                  orders=sorted([k,n] for k,n in results.items()),
                  valid=sum(n for k,n in results.items() if k<=threshold),
                  trace=digest.hexdigest())
    return Diagram(root,dict(levels),costs_tuple,spec,gain,opt.real,opt.limit,evidence)
