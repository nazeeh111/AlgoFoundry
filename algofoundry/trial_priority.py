"""Choose which proposal to price when identifying an exact empirical fit.

The predictor sees a candidate only through its frequency and contiguity
in two unpriced schedules. It receives no labels, physical coefficients,
precision, task ID or family ID during deployment. Predictions have no
role in deciding the value or the stopping condition of a fit.
"""
from hashlib import sha256
from math import isqrt

import numpy as np
from .center_fit import pair
from .small_fit import SmallFit
from .two_attempts import require


UNIT = 10000
DIM = 16
FIELDS = ("intercept","ambiguity","multiplicity","first","second","first_length",
          "second_length","first_component","second_component","first_both",
          "appears_both","first_rank","second_rank","first_share","solid","runs")


def fixed_sqrt(x,y):
    return isqrt(x*UNIT*UNIT//y)


def schedule(record):
    """Strip numerical identities. Densely recode in order of first occurrence."""
    code = {}
    ranges = [[[hi,code.setdefault(i,len(code)),code.setdefault(j,len(code))]
               for hi,i,j in span] for span in record["ranges"]]
    require(list(code)==list(range(len(code))),"noncanonical coordinates")
    return dict(unit=record["unit"],features=record["features"],ranges=ranges)


def descriptors(item):
    """Measure agreement across the complete action space in integer units."""
    m = 1+2*item["unit"]
    n = 1+max(max(q[1:]) for spans in item["ranges"] for q in spans)
    counts = [[0,0] for _ in range(n)]
    peak = [[0,0] for _ in range(n)]
    charts = [[0,0] for _ in range(n)]
    runs = [[0,0] for _ in range(n)]
    for g,spans in enumerate(item["ranges"]):
        start = 0
        previous = [None,None]
        width = [0,0]
        for hi,a,b in spans:
            require(a!=b and start<=hi<m,"invalid candidate interval")
            for side,j in enumerate((a,b)):
                if previous[side]!=j:
                    runs[j][side]+=1
                    width[side]=0
                    previous[side]=j
                width[side]+=hi-start+1
                counts[j][side]+=hi-start+1
                peak[j][side]=max(peak[j][side],width[side])
                charts[j][side] |= 1<<g
            start = hi+1
        require(start==m,"short interval")
    ranks = [{v:sum(row[t]>v for row in counts) for v in {q[t] for q in counts}}
             for t in (0,1)]
    scale = 2*m
    result = []
    for j,(first,second) in enumerate(counts):
        a,b = peak[j]
        left,right = charts[j]
        total = first+second
        require(0<total<=scale,"unused proposal")
        result.append((UNIT,UNIT*(n-2)//(n+2),fixed_sqrt(total,scale),
                       UNIT*first//scale,UNIT*second//scale,
                       fixed_sqrt(first,scale),fixed_sqrt(second,scale),
                       fixed_sqrt(a,m),fixed_sqrt(b,m),UNIT*int(left==3),
                       UNIT*int((left|right)==3),UNIT//(ranks[0][first]+1),
                       UNIT//(ranks[1][second]+1),UNIT*first//total,UNIT*(a+b)//total,
                       UNIT//sum(runs[j])))
    return result


def dot(x,w):
    return sum(a*b for a,b in zip(x,w,strict=True))


def learn(features,observed):
    """Penalized Bernoulli likelihood on the original public disclosure log."""
    X=np.asarray([features[i][j] for i,j,_ in observed],dtype=float)/UNIT
    y=np.asarray([int(v) for _,_,v in observed],dtype=float)
    require(X.shape==(len(y),DIM) and set(y)=={0.,1.},"training population")
    w=np.zeros(DIM)
    for _ in range(12):
        fitted=1/(1+np.exp(-np.clip(X@w,-30,30)))
        gradient=X.T@(fitted-y)+w
        hessian=X.T@((fitted*(1-fitted))[:,None]*X)+np.eye(DIM)
        w-=np.linalg.solve(hessian,gradient)
    return [int(round(v*1000000)) for v in w]


def contest(rows,oracle,preference,*,batch=1,seed="0"):
    """Reject a lower-bound minimizer upon its first new failure.

    A proposal is relevant only if its predecessor, when one exists,
    is already a known failure. Batch size one gives immediate rejection.
    Larger blocks may pay for more labels before the next decision.
    """
    require(type(batch) is int and batch>0,"invalid batch size")
    solver=SmallFit(rows)
    features = [descriptors(r) for r in rows]
    failures=set()
    if isinstance(preference,str):
        require(preference in ("hash","rare","second","compact","impact"),"unknown rule")
    else:
        require(len(preference)==DIM and all(type(x) is int for x in preference),"priority weights")
    known = [{} for _ in rows]
    simulations=0
    def order(i,j):
        nonlocal simulations
        key=sha256(f"{seed}/tie/{i}/{j}".encode()).digest()
        x=features[i][j]
        if preference=="hash":
            score=0
        elif preference=="rare":
            score=-x[2]
        elif preference=="second":
            score=-x[13]
        elif preference=="compact":
            score=-x[7]
        elif preference=="impact":
            simulations+=1
            higher,alternate=solver.solve(failures|{(i,j)})
            require(higher>=value,"nonmonotone counterfactual")
            moved=sum(pair(r,policy.select(r["features"]))!=pair(r,alternate.select(r["features"]))
                      for r in rows)
            score=((higher-value)*(len(rows)+1)+moved)*(UNIT+1)-x[13]
        else:
            score=dot(x,preference)
        return -score,key,i,j
    history = []
    total=0
    value,policy=solver.solve(failures)
    while True:
        pending=[]
        for i,(row,seen) in enumerate(zip(rows,known,strict=True)):
            for j in pair(row,policy.select(row["features"])):
                if j not in seen:
                    pending.append(order(i,j))
                    break
                if not seen[j]:
                    break
        queries=[]
        pending.sort()
        for _,_,i,j in pending[:batch]:
            response=oracle(i,j)
            require(type(response) is bool,"verdict")
            known[i][j]=response
            if response:
                failures.add((i,j))
            queries.append([i,j,int(response)])
            total+=1
        history.append(dict(weights=policy.export(),floor=value,queries=queries))
        if not pending:
            return dict(weights=policy.export(),loss=value,queries=total,history=history,
                        failures=len(failures),simulations=simulations)
        # A success leaves the objective and canonical choice unchanged.
        if any(answer for _,_,answer in queries):
            value,policy=solver.solve(failures)
