"""Exact uncertainty and one-calibration minimax regret for monic instruments.

A guarantee is over all integer completions with the given terminal row.
The adversary knows the distribution of choices and commits before sampling.
The free option and price bounds use the same convention as the scored panel.
"""
from dataclasses import dataclass
from fractions import Fraction
from math import prod

from algofoundry.response_search import PRIMES, actions, require, table


def bounds(terminal, cap=59):
    """Free cost and exact intervals for the returned cost after one purchase."""
    initial, candidates = actions(terminal, cap)
    low = {}
    for a in candidates:
        low[a.time] = min(low.get(a.time,initial.reads),a.lower)
    # Time zero has an empty prefix, hence the lower bound is its exact price.
    free = low.pop(0,initial.reads)
    return free, {t:(v,min(free,v+t)) for t,v in sorted(low.items()) if v<free}


def completion(terminal, requested, cap=59):
    """Produce one full witness. Unspecified live rows take their highest prices."""
    free, intervals = bounds(terminal,cap)
    require(isinstance(requested,dict) and all(type(t) is int and t in intervals
            and type(x) is int and intervals[t][0]<=x<=intervals[t][1]
            for t,x in requested.items()),"unattainable price request")
    primes = [p for p in PRIMES if 11<=p<=cap]
    modulus = prod(primes)
    blend = {p:(modulus//p)*pow(modulus//p,-1,p) for p in primes}
    rows = [[0]*t+[1] for t in range(len(terminal)-1)]
    for t,(low,high) in intervals.items():
        forced = requested.get(t,high)-low
        for p in primes:
            legal,inverses = table(p)
            cancel = inverses[terminal[t]%p]
            u = cancel if cancel in legal else legal[0]
            for i,x in enumerate(terminal[:t]):
                # The forced positions stay nonzero for *every* allowed scale.
                residue = int(x%p==0) if i<forced else (-u*x)%p
                rows[t][i] += blend[p]*residue
        rows[t][:-1] = [v%modulus for v in rows[t][:-1]]
    return rows+[list(terminal)]


@dataclass(frozen=True)
class Game:
    """An optimal policy, a matching distribution of counterexamples and the value."""
    policy: dict
    adversary: dict
    regret: Fraction


def _game(free,intervals):
    require(type(free) is int and free>=1,"invalid prior")
    gains, guaranteed, width = {}, {}, {}
    for t,(lower,upper) in intervals.items():
        require(type(t) is int and t>0 and type(lower) is int and type(upper) is int
                and 1<=lower<upper<=free and upper>=free-1,"invalid price interval")
        gains[t],guaranteed[t],width[t] = free-lower,free-upper,upper-lower
    return gains,guaranteed,width


def _distribution(law,keys):
    require(set(law)==set(keys) and all(isinstance(v,Fraction) and v>=0 for v in law.values())
            and sum(law.values())==int(bool(keys)),"invalid distribution")


def verify(free, intervals, proof):
    """Rational optimality check. Only the two probability vectors are needed."""
    g,d,a = _game(free,intervals)
    q,y = proof.policy,proof.adversary
    _distribution(q,g)
    _distribution(y,g)
    require(type(proof.regret) is Fraction and proof.regret>=0,"invalid value")
    if g:
        saving = sum(q[i]*d[i] for i in g)
        ceiling = max(g[j]-a[j]*q[j] for j in g)-saving
        floor = sum(g[j]*y[j] for j in g)-max(d[i]+a[i]*y[i] for i in g)
        require(ceiling==proof.regret==floor,"regret certificate failed")
    else:
        require(proof.regret==0,"nothing to inspect")
    return proof


def one(free, intervals):
    """Exact minimax law in O(m log m) rational operations on m live rows."""
    g,d,a = _game(free,intervals)
    if not g:
        return verify(free,intervals,Game({}, {}, Fraction(0)))
    order = sorted(g,key=lambda j:(-g[j],j))
    D = max(d.values())
    # Find the smallest feasible common ceiling z on g[j] - a[j] q[j].
    numer,denom,z = Fraction(-1),Fraction(0),Fraction(0)
    for j in order:
        numer += Fraction(g[j],a[j])
        denom += Fraction(1,a[j])
        z = max(z,numer/denom)
    # With a guaranteed saving, minimize z-1 plus the mass on ordinary rows.
    if D:
        slope = Fraction(0)
        for j in order:
            if not d[j]:
                slope += Fraction(1,a[j])
                if slope>=1:
                    z = max(z,Fraction(g[j]))
                    break
    q = {j:max(Fraction(0),(g[j]-z)/a[j]) for j in order}
    anchor = next(j for j in order if d[j]==D)
    q[anchor] += 1-sum(q.values())
    value = max(g[j]-a[j]*q[j] for j in g)-sum(d[j]*q[j] for j in g)

    # Dual game. At ceiling v, fill the highest gains first with caps (v-d[j])/a[j].
    # Test all prefix saturation points and the endpoint v=D in one scan.
    num,den = Fraction(1),Fraction(0)
    gx,gd = Fraction(0),Fraction(0)
    best = None
    for j in order:
        num += Fraction(d[j],a[j])
        den += Fraction(1,a[j])
        gx += Fraction(g[j],a[j])
        gd += Fraction(g[j]*d[j],a[j])
        v = num/den
        if v>=D:
            best = max(best or (Fraction(-1),v),(v*gx-gd-v,v))

    def fill(v):
        left = Fraction(1)
        y = {}
        for j in order:
            y[j] = min(left,(v-d[j])/a[j])
            left -= y[j]
        return y,left

    boundary,missing = fill(Fraction(D))
    if not missing:
        candidate = (sum(g[j]*boundary[j] for j in g)-D,Fraction(D))
        best = max(best or candidate,candidate)
    require(best is not None and value==best[0],"primal and dual differ")
    return verify(free,intervals,Game(q,fill(best[1])[0],value))


def risk(free, intervals, law):
    """Worst expected excess reads for any fixed one-purchase distribution."""
    g,d,a = _game(free,intervals)
    _distribution(law,g)
    if not g:
        return Fraction(0)
    return max(g[j]-a[j]*law[j] for j in g)-sum(d[j]*law[j] for j in g)


if __name__=="__main__":
    from algofoundry.boundary_signal import row
    for last,cap in ((row(20),59),((1,19,1,1),11)):
        free,prices = bounds(last,cap)
        proof = one(free,prices)
        print("order",len(last)-1,"prior",free,"regret",str(proof.regret))
        print("policy",{t:str(q) for t,q in proof.policy.items() if q})
        print("adversary",{t:str(q) for t,q in proof.adversary.items() if q})
