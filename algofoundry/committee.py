"""Candidate support among every optimal and one-step suboptimal algorithm.

The prior gives one vote to each constant action and one to each
(cut, left action, right action) tuple. Action equivalence means equal
ordered pairs on the complete batch. This prior is a design choice.
"""
from hashlib import sha256
from .small_fit import SmallFit
from .trial_priority import FIELDS,descriptors,schedule
from .two_attempts import require

INPUTS=FIELDS+("support","near_support","forced","retry_share","double_share",
               "uncertainty","is_retry","would_double","near_uncertainty","forced_twice")


def pack(buffer,records,seed):
    rows=[schedule(r) for r in records]
    solver=SmallFit(rows)
    n=len(rows)
    require(1<=n<=16 and len(solver.actions)<=16384,"batch outside bounds")
    items=list(solver.index)
    def key(z):
        i,j=z
        return sha256(f"{seed}/tie/{i}/{j}".encode()).digest(),i,j
    ranks={z:j for j,z in enumerate(sorted(items,key=key))}
    print(n,len(items),len(solver.actions),len(solver.cuts),file=buffer)
    x=[descriptors(r) for r in rows]
    for i,j in items:
        print(ranks[i,j],*x[i][j],file=buffer)
    for u in range(len(solver.actions)):
        print(*(int(z[i,u]) for i in range(n) for z in (solver.first,solver.second)),file=buffer)
    for side in solver.subset:
        print(sum(int(z)<<i for i,z in enumerate(side)),file=buffer)
    return items,solver


def influence(solver,known):
    """Return next-proposal votes at L and L+1 for the optimistic fit.

    Missing information is provisionally successful. Every candidate
    appears on just one task, at most once in a selected ordered pair.
    The query history is needed only to remove already purchased offers.
    """
    import numpy as np
    flags=np.zeros(solver.shape,dtype=np.int64)
    for q in known:
        flags[solver.index[q]]=1
    first,second=solver.first,solver.second
    debit=flags[first]*(1+flags[second])
    across=debit.sum(axis=0)
    masks=solver.subset.reshape(-1,len(first)).astype(np.int64)
    L=masks@debit
    R=across-L
    left=L.min(axis=1,keepdims=True)
    right=R.min(axis=1,keepdims=True)
    best=across.min()
    if masks.size:
        best=min(best,(left+right).min())

    def contribution(a,b,optimum,level):
        mass=np.zeros_like(a)
        for i in range(1+int(level-best)):
            offset=optimum+i
            mass+=(a==offset)*(b==level-offset).sum(axis=1,keepdims=True)
        return mass

    def multiplicity(level):
        x=(across==level).astype(np.int64)
        return x+masks.T@contribution(L,R,left,level)+(1-masks).T@contribution(R,L,right,level)

    zero=multiplicity(best)
    one=multiplicity(best+1)
    total,near=int(zero[0].sum()),int(one[0].sum())
    require(total>0 and all(zero.sum(axis=1)==total) and all(one.sum(axis=1)==near),"nonuniform counts")
    next_offer=np.where(flags[first],second,first)
    def count(i,j):
        hit=next_offer[i]==solver.index[i,j]
        a=int(zero[i,hit].sum())
        b=int(one[i,hit].sum())
        second_role=int(zero[i,hit & (debit[i]==1)].sum())
        double=int(zero[i,hit & (debit[i]==0) & (flags[second[i]]==1)].sum())
        return a,b,second_role,double
    return int(best),total,near,count


def counters(solver,rows,bad):
    """Score all provisional offers, with no hypothetical refits."""
    from .center_fit import pair
    value,policy=solver.solve(bad)
    floor,n,q,counts=influence(solver,bad)
    require(value==floor,"optimizer disagreement")
    result={}
    unit=10000
    for i,r in enumerate(rows):
        first,second=pair(r,policy.select(r["features"]))
        retry=(i,first) in bad
        j=second if retry else first
        if (i,j) in bad:
            continue
        a,b,r2,d=counts(i,j)
        require(a>0 and a>=r2+d,"missing support")
        p=unit*a//n
        pn=unit*(a+b)//(n+q)
        result[i,j]=(p,pn,unit*int(a==n),unit*r2//a,unit*d//a,
            unit-abs(2*p-unit),unit*int(retry),unit*int(not retry and (i,second) in bad),
            unit-abs(2*pn-unit),unit*int(d==n and b==q))
    return value,policy,result,n,q


def score(terms,x):
    return sum((x[i]*x[j]//10000)*weight for i,j,weight in terms)


def run(rows,terms,buy,seed):
    """Choose the next experiment, receiving strictly one bit per purchase.

    Inputs are schedules (anonymous IDs) and integer weights. buy(i,j)
    returns True for a failed experiment. The callback owns any real
    data and the cost oracle. Public offers are logged before disclosure.
    """
    rows=[schedule(r) for r in rows]
    require(all(len(z)==3 and all(type(x) is int for x in z) and
                0<=z[0]<=z[1]<len(INPUTS) and 0<abs(z[2])<=2**40 for z in terms),
            "invalid weights")
    require(1<=len(rows)<=16,"unsupported batch")
    solver=SmallFit(rows)
    require(len(solver.actions)<=16384,"action bound")
    fixed=[descriptors(r) for r in rows]
    tie={pos:sha256((seed+"/tie/%d/%d"%pos).encode()).digest() for pos in solver.index}
    bad=set()
    seen=set()
    trace=[]
    fits=0
    while True:
        value,guide,terms_by_key,n,q=counters(solver,rows,bad)
        fits+=1
        order=[]
        for (i,j),suffix in terms_by_key.items():
            if (i,j) not in seen:
                s=score(terms,fixed[i][j]+suffix)
                order.append((-s,tie[i,j],i,j))
        if not order:
            return dict(loss=value,weights=guide.export(),queries=len(trace),
                        rejections=len(bad),fits=fits,history=trace)
        changed=False
        for neg,_,i,j in sorted(order):
            require((i,j) not in seen,"duplicate")
            answer=buy(i,j)
            require(type(answer) is bool,"one binary outcome required")
            trace.append(dict(query=[i,j],failed=answer,priority=-neg,optimistic=value,
                              optimum_count=n,near_count=q))
            seen.add((i,j))
            if answer:
                bad.add((i,j))
                changed=True
                break
        if not changed:
            return dict(loss=value,weights=guide.export(),queries=len(trace),
                        rejections=len(bad),fits=fits,history=trace)
