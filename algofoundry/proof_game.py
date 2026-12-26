"""Exact minimax order between two distinct empirical winners.

The restricted game produces candidate strategies, then a weighted
Bellman best response permits any other order with at most one test.
If that response breaks the certificate the solver explicitly fails.
"""
from fractions import Fraction as F
from itertools import combinations
from math import lcm
import numpy as np

from .convex import require
from .proof_map import contrasts,resolve
from .query_order import Plan,conditional,prefix_costs,unresolved


def line_game(lines):
    """Lower the upper envelope of a finite set of lines on [0,1].

    A pair (a,b) denotes (1-t)*a+t*b. Return the smallest optimal t.
    """
    require(lines,"empty game")
    points={F(0),F(1)}
    for (a,b),(c,d) in combinations(lines,2):
        delta=b-a-d+c
        if delta:
            t=F(c-a,delta)
            if 0<t<1:
                points.add(t)
    return min((max(a+(b-a)*t for a,b in lines),t) for t in points)


def response(values,hits,masks,challengers):
    """One order on all libraries. Average read costs before minimizing."""
    d=len(values[0])
    require(all(type(weight) is int and weight>0 for weight,r in challengers),"bad weights")
    require(len(hits)==len(values) and sum(w for w,_ in challengers)*d*len(values)<1<<63,
            "weight overflow")
    table=np.zeros((1<<d,len(values)),dtype=np.int64)
    for weight,allowed in challengers:
        fired=[tuple(sorted({masks[i] for i in r&allowed})) for r in hits]
        table+=weight*unresolved(fired,d).astype(np.int64)
    totals=table.sum(axis=1)
    arrivals=prefix_costs(totals)
    cost,path=arrivals[-1]
    plan=Plan(path,None,None,(),())
    current=(cost,0)
    tests=[]
    for i in range(d):
        x=np.array([a[i] for a in values],dtype=object)
        result,m=conditional(x,i,table,totals,arrivals)
        if result is None:
            tests.append(None)
            continue
        v,w=result
        tests.append(v)
        key=v,len(w.prefix),w.prefix,i
        if key<current:
            current,plan=key,w
    return dict(total=current[0],policy=plan.export(),by_test=tests,static=cost)


def game(values,observed,masks,table):
    """Find a saddle point using no target measurements or search outcomes."""
    fixed=set(table["base"])
    candidates=list(dict.fromkeys(Plan.load(v["fit"]["adaptive"]) for v in table["solves"]))
    require(len(candidates)==2,"expected two distinct orders")
    a=resolve(table,[])[1]
    b=next(i for i in candidates if i!=a)
    hits=list(map(frozenset,observed))
    terms=[]
    variables=set()
    allowed=frozenset(range(len(masks)))
    for program in (a,b):
        low,groups=contrasts(program,values,masks,hits,fixed,allowed)
        sets=[(s,w) for s,w in sorted(groups.items())]
        terms.append(dict(base=low+sum(groups.values()),reductions=sets))
        for group in groups:
            variables.update(group)
    def walk(node):
        if "test" in node:
            variables.add(node["test"])
            walk(node["absent"])
            walk(node["present"])
    walk(table["root"])
    require(len(variables)<=12,"restricted game would exceed the declared enumeration limit")
    payoffs={}
    for k in range(len(variables)+1):
        for active in combinations(sorted(variables),k):
            optimum,preferred=resolve(table,active)
            bills=[s["base"]-sum(w for q,w in s["reductions"] if set(q)&set(active)) for s in terms]
            require(min(bills)==optimum and bills[(a,b).index(preferred)]==optimum,"invalid reduction")
            payoffs[active]=tuple(v-optimum for v in bills)
    mixed,prob=line_game(list(payoffs.values()))
    # Two extreme environments, each making one action optimal.
    env=[max(payoffs,key=lambda group:payoffs[group][j]) for j in (1,0)]
    dual,q=line_game([(-x,-y) for x,y in zip(*(payoffs[k] for k in env))])
    require(0<prob<1 and 0<q<1 and -dual==mixed,"no two-environment solution")
    weights=[q.denominator-q.numerator,q.numerator]
    against=[(n,fixed|set(menu)) for n,menu in zip(weights,env)]
    best=response(values,hits,masks,against)
    oracle=sum(w*resolve(table,menu)[0] for w,menu in zip(weights,env))
    require(F(best["total"]-oracle,sum(weights))==mixed,"a third program improves the game")
    return dict(actions=[a.export(),b.export()],reductions=terms,
                payoff=[dict(proofs=key,regret=val) for key,val in payoffs.items()],
                p_second=str(prob),worst=str(mixed),environments=env,mass=weights,
                hindsight=oracle,unrestricted_response=best)
