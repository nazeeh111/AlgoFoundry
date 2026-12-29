"""Independent dual certificates for closest policies, using exact arithmetic only.

No optimization or compiler module is imported. A witness prices the separate
one-cheap-row completions. Its weighted inequalities prove a lower bound on
the amount of probability that any feasible proposal must move.
"""
from fractions import Fraction as F
from itertools import combinations


def check(ok,why):
    if not ok:
        raise ArithmeticError(why)


def validate_intervals(free,I):
    check(type(free) is int and free>0 and all(
        type(t) is int and t>0 and type(lo) is int and type(hi) is int
        and 1<=lo<hi<=free and free-hi in (0,1) for t,(lo,hi) in I.items()),
        "expected integer price intervals")


def _law(q,I):
    check(all(type(t) is int for t in q) and set(q)==set(I) and all(type(v) is F and v>=0 for v in q.values()) and
          sum(q.values())==int(bool(I)),"bad distribution")


def excess(free,I,q):
    """Maximum expected regret against the individual single-row completions."""
    validate_intervals(free,I)
    _law(q,I)
    upper = sum((q[i]*I[i][1] for i in I),F(0))
    return max((upper-lo-q[i]*(hi-lo) for i,(lo,hi) in I.items()),default=F(0))


def verify(free,I,prior,limit,q,weights):
    """Verify optimality directly without assuming how a witness was constructed."""
    _law(prior,I)
    check(type(limit) in (F,int) and limit>=0 and excess(free,I,q)<=limit,"infeasible law")
    check(all(type(t) is int for t in weights) and set(weights)==set(I) and all(type(v) is F and v>=0 for v in weights.values()),
          "bad multipliers")
    total = sum(weights.values(),F(0))
    value = {i:total*(free-hi)+weights[i]*(hi-lo) for i,(lo,hi) in I.items()}
    # Raising small payoffs cannot weaken the required expectation for
    # feasible laws. Clipping to a unit range can be tight when the new
    # law drops an original coordinate to zero.
    cutoff = max(value.values(),default=F(0))-1
    departure = sum((max(F(0),q[i]-prior[i]) for i in I),F(0))
    bound = sum(weights[i]*(free-I[i][0]-limit)-prior[i]*max(cutoff,value[i]) for i in I)
    check(departure==bound,"gap in variation certificate")
    return departure


def _vertex(conditions):
    """Intersect pairs of supporting lines in two dimensions, with no tolerances."""
    for (a,b,c),(d,e,f) in combinations(sorted(conditions),2):
        det = a*e-b*d
        if det:
            x,y = F(c*e-b*f,det),F(a*f-c*d,det)
            if all(u*x+v*y<=k for u,v,k in conditions):
                return x,y
    return None


def witness(free,I,prior,limit,q):
    """Find multipliers by complementary slackness. Verification is separate."""
    _law(prior,I)
    check(type(limit) in (F,int) and limit>=0 and excess(free,I,q)<=limit,"violated regret constraint")
    if prior==q:
        return {i:F(0) for i in I}
    price = sum(q[i]*I[i][1] for i in I)
    active = {i for i,(lo,hi) in I.items() if price-lo-q[i]*(hi-lo)==limit}
    for nonnegative in (True,False):
        # x = clipping level and y = x - total. Increasing
        # coordinates have payoff x+1, decreasing ones have payoff x.
        halfplanes = {(-1,0,0),(-1,1,0),(0,-1 if nonnegative else 1,0)}
        low,high = [F(0)]*3,[F(0)]*3
        for i,(lo,hi) in I.items():
            k = free-hi
            check(k in (0,1) and hi>lo,"unexpected price interval")
            p,m = int(q[i]>prior[i]),int(q[i]<prior[i])
            halfplanes.add((k-1,-k,1-m))
            if i not in active:
                if q[i]:
                    halfplanes.add((1-k,k,-p))
                continue
            unit = F(1,hi-lo)
            high[k] += unit
            high[2] += unit*(1-m)
            if q[i] and (k==0 or nonnegative or p):
                low[k] += unit
                low[2] += unit*p
        halfplanes.add((low[0]-1,low[1]+1,-low[2]))
        halfplanes.add((1-high[0],-1-high[1],high[2]))
        result = _vertex(halfplanes)
        if result is None:
            continue
        x,y = result
        w = (x,y)
        multipliers = {i:F(0) for i in I}
        for i in active:
            lo,hi = I[i]
            if q[i]:
                multipliers[i] = max(F(0),w[free-hi]+int(q[i]>prior[i]))/(hi-lo)
        rest = x-y-sum(multipliers.values())
        for i in sorted(active):
            lo,hi = I[i]
            capacity = (w[free-hi]+1-int(q[i]<prior[i]))/(hi-lo)
            extra = min(rest,capacity-multipliers[i])
            multipliers[i] += extra
            rest -= extra
        check(rest==0,"incomplete certificate")
        verify(free,I,prior,limit,q,multipliers)
        return multipliers
    raise ArithmeticError("no exact lower certificate found")
