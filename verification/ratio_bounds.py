"""Check all small supports directly by evaluating a polynomial at x-1.

The maxima below enumerate every endpoint sign. They do not use the
influence row or the two-corner rule to decide which signs to try.
Integers are scaled to a common denominator before taking differences.
"""
from collections import Counter
from fractions import Fraction
from itertools import combinations, product
from math import comb
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from algofoundry.ratio_budget import (aligned, fixed_safe, frontier, indicator,
                                      influence, minimum, protect, witness, worst)


def verify(condition, detail):
    if not condition:
        raise ArithmeticError(detail)


def shifted(row):
    # Horner expansion of sum_i row[i] * (x-1)^i.
    v = [row[-1]]
    for x in row[-2::-1]:
        v = [x-v[0]]+[a-b for a,b in zip(v,v[1:])]+[v[-1]]
    return v


def leakage(row):
    return sum(map(abs,shifted(row)[:-1]))


def extremum(n, subset, err, H, counts):
    p, q = err.numerator+err.denominator, err.denominator
    t = len(subset)
    scale = (p*q)**t
    values = [p**i*q**(2*t-i) for i in range(2*t+1)]
    c = [comb(n,i) for i in range(n+1)]
    peak = -1
    for patterns in product((-1,1), repeat=t):
        v = [0]*n
        for j, direction in zip(subset, patterns):
            v[j] = direction
        h = t
        row = [scale]*(n+1)
        for i in reversed(range(n)):
            h += v[i]
            row[i] = c[i]*values[h]
        peak = max(peak, leakage(row))
    counts["vertices"] += 1 << t
    return Fraction(H*peak,scale)


def bracket(plan):
    # An interval strictly below/at or above the true breakpoint.
    a,b = plan.polynomial
    unit = 1 << 80
    l,r = 0,unit
    while r-l>1:
        m = (l+r)//2
        if a*m*m+b*m*unit < unit*unit:
            l = m
        else:
            r = m
    lo,hi = Fraction(l,unit),Fraction(r,unit)
    verify(plan.safe(lo) and not plan.safe(hi), "wrong root or decision")
    return lo,hi


def check_dimension(n, H, counts):
    full = set(range(n))
    coeff = [comb(n,i) for i in range(n+1)]
    # One modified jump measures its exact amplification.
    observed = []
    for i in range(n):
        obs = [v*(2 if j<=i else 1) for j,v in enumerate(coeff)]
        observed.append(leakage(obs))
    verify(observed == influence(n), "wrong individual amplification")
    # Check coefficientwise endpoint errors using a common denominator.
    scale = 1+H*(3**n-1)
    greatest = 0
    for signs in product((-1,1), repeat=n+1):
        row = [a*(scale+sign) for a,sign in zip(coeff,signs)]
        greatest = max(greatest,Fraction(H*leakage(row),row[-1]))
        counts["independent_rows"] += 1
    verify(greatest==1,"independent endpoint")

    plans = list(frontier(n,H))
    verify([p.protected for p in plans] == list(range(n,-1,-1)), "incomplete frontier")
    verify(plans[0].safe(10**40), "all exact")
    for t in range(1,n+1):
        plan = plans[t]
        verify(protect(n,n-t,H) == plan, "different protection selection")
        chosen = tuple(sorted(full-set(range(plan.left,plan.stop))))
        lo,hi = bracket(plan)
        zone,threshold = worst(n,t,H)
        pmax = 0
        for I in combinations(range(n),t):
            counts["supports"] += 1
            a = extremum(n,I,threshold,H,counts)
            pmax = max(pmax,a)
            if I == tuple(range(*zone)):
                verify(a == 1, ("missed adversary", n,I,H))
                attack = max(aligned(n,I,threshold),key=lambda r:indicator(r,H))
                rival, target = witness(attack,H)
                sense = lambda seq,w: abs(sum(x*y for x,y in zip(seq,w)))
                verify(sense(rival,coeff)==0 and sense(target,coeff)==1 and
                       sense(rival,attack) == sense(target,attack), "bad witness")
            # At hi even a different placement cannot remain strictly correct.
            at = extremum(n,I,hi,H,counts)
            verify(at>=1, ("better placement",n,t,H,I))
            if I==chosen:
                below = extremum(n,I,lo,H,counts)
                verify(below<1 and fixed_safe(n,I,lo,H) and not fixed_safe(n,I,hi,H),
                       ("premature loss",n,t,H,I))
            L = sum(observed[i] for i in I)
            edge = Fraction(1,L-1) if t>1 else Fraction(1,L)
            peak = extremum(n,I,edge,H,counts)
            predicted = max(indicator(r,H) for r in aligned(n,I,edge))
            verify(peak == predicted, ("nonalternating optimum",n,t,I,H))
        verify(pmax==1, ("wrong sparse threshold", n,t,H,pmax))
        verify(minimum(n,hi,H).protected>plan.protected, ("bad minimum", n,t,H))
        counts["budgets"] += 1


if __name__=="__main__":
    tally = Counter()
    for n in range(1,10):
        for H in (1,2):
            check_dimension(n,H,tally)
        print("through",n,dict(sorted(tally.items())),flush=True)
