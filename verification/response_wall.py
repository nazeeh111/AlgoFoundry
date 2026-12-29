"""Run the update equations and reprice residue supports independently."""
from collections import Counter
from pathlib import Path
from itertools import product
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.boundary_signal import prepare
from algofoundry.response_search import search
from verification.response_oracle import archive, bases, insist


def forward(n):
    # Push one unit from the origin for n updates.
    v = [1]
    for _ in range(n):
        x = v+[0, 0]
        v = [x[0]+x[1]] + [x[j-1]+2*x[j]+x[j+1] for j in range(1,len(x)-1)]
    return v


def backward(n):
    # Inverse coefficients (-1)^(n-j) binom(n+j, 2j), via consecutive ratios.
    v = [(-1)**n]
    for j in range(n):
        x, rem = divmod(-v[-1]*(n+j+1)*(n-j), (2*j+1)*(2*j+2))
        insist(rem==0, "integer inverse")
        v.append(x)
    return v


def evolve(z):
    v, signal = list(z), []
    while v:
        signal.append(v[0])
        v = ([v[0]+v[1]]+[x+2*y+z for x,y,z in zip(v,v[1:],v[2:])] if len(v)>1 else [])
    return signal


def restore(signal):
    return [sum(a*b for a,b in zip(backward(i), signal)) for i in range(len(signal))]


def lab(p, policies, tally):
    n, decide = prepare(3,p)
    earlier = n-p
    plan = {}
    for name in ("initial", "counts", "paths", "final", "pooled", "permuted"):
        program, log = search(forward(n),forward,policies[name])
        plan[name] = program
        insist(len(log)==1, "expected a single inspection")
        tally[name] += int(program.reads==2)
        if name in ("counts","paths","final","pooled"):
            insist(program.period==p and program.time==earlier and
                   [i for i,_ in program.taps]==[n-2,n] and
                   sum(x for _,x in program.taps)%p==0, "unexpected design")
    for a,b,c,d in product((-2,-1,1,2), (-2,-1,1,2), (0,1), (0,1)):
        spec = [(i%2, (-2,2,-1,1)[(i+a*b)%4]) for i in range(n+1)]
        spec[n], spec[earlier] = (c,a), (d,b)
        signals = [[x if h==j else 0 for h,x in spec] for j in range(2)]
        initial = [restore(col) for col in signals]
        insist([evolve(z) for z in initial] == signals, "failed physical recurrence")
        probes = []
        def read(i):
            probes.append(i)
            return tuple(z[i] for z in initial)
        for run in (decide, plan["final"].select):
            probes.clear()
            insist(run(read)==c and sorted(probes)==[n-2,n], "incorrect or extra probes")
        tally["physical"] += 1
    return plan["final"]


def large(k,p,h,expected=None):
    n, policy = prepare(k,p,h)
    a = backward(n)
    b = backward(n-2)+[0,0]
    scale = next(j for j in range(1,p) if (k*j)%p==1)
    lifted = [(scale*(x-y)+p//2)%p-p//2 for x,y in zip(a,b)]
    active = {i for i,x in enumerate(lifted[:-1]) if x}
    insist(active == {(j*p+1)//2 for j in range(1,k,2)}, "unexpected residual indices")
    budget = sum(map(abs,lifted[:-1]))*h
    amp = min(range(1,h+1), key=lambda z: min(z*scale%p,-z*scale%p))
    peak = min(amp*scale%p,-amp*scale%p)
    insist(peak>budget,"margin")
    # Put every nonzero earlier term on the same rival. All other
    # times receive a legal unit value in that same channel.
    rival = [-h if x<0 else h for x in lifted[:-1]]+[0]
    inputs = {i:(sum(z*y for z,y in zip(row,rival)), amp*row[-1])
              for i,row in ((n,a),(n-2,b))}
    insist(policy(inputs.__getitem__)==1, "wrong winner")
    if expected is not None:
        kernel = forward(n)
        # Check every modulus from H+1 through 2n+1. For this finite
        # check include 4 or the odd primes only when H=2. For larger
        # H use all prime powers and composites in the displayed range.
        if h==2:
            choices = bases(2*n+1)
        else:
            choices = range(h+1,2*n+2)
        def count(modulus):
            seen = 0
            for v in reversed(kernel):
                seen += v%modulus != 0
                if seen>expected:
                    return seen
            return seen
        cost = min(count(modulus) for modulus in choices)
        insist(cost==expected, ("minimum support", n, cost))
    print(k,p,h,"order",n,"margin",peak-budget,"support check",expected,flush=True)


def tie():
    k,p = 11,397
    n = (k*p+1)//2
    scale = next(j for j in range(1,p) if (k*j)%p==1)
    a,b = backward(n), backward(n-2)+[0,0]
    signed = [((x-y)*scale+p//2)%p-p//2 for x,y in zip(a,b)]
    insist(abs(signed[-1]) == 2*sum(map(abs,signed[:-1])) == 36, "expected a tie")
    try:
        prepare(k,p)
    except ValueError:
        return
    raise ArithmeticError("uncertified prime admitted")


def main():
    history = archive("results/response/training.zlib")
    policies = history["policies"]
    insist(policies["final"]==json.loads(Path("model/response.json").read_bytes()), "unbound")
    tally = Counter()
    for p in bases(59):
        if p>=11:
            program = lab(p,policies,tally)
            print("period",p,program,flush=True)
    print(dict(tally),flush=True)
    for args in ((5,47,4),(7,179,6),(11,409,2),(5,67,4,6),(7,193,6,8),(11,461,2,12)):
        large(*args)
    tie()
    print("Verified the tie just outside the uniform bound")


if __name__ == "__main__":
    main()
