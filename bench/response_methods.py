"""Frozen selectors on public final rows. No family, parameters or hidden cells.

A time purchase returns the complete earlier row. Charge one observation
even if several candidate periods are tested at that time. The row at
time zero is fixed by the monic convention, hence included in every prior.
"""
from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json
import zlib

from algofoundry.response_search import (Q, FEATURES, actions, after, compile_program,
                                         key, require)


def pack(item):
    return (json.dumps(item, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()


TRAINED = ("initial", "counts", "paths", "final", "counts_alone", "paths_alone",
           "products_alone", "pooled", "reverse", "permuted", "no_shift", "no_time", "neural")
FIXED = ("floor", "strict_floor", "period", "shift", "hybrid", "forecast", "retrieve", "shuffle", "adaptive")
METHODS = TRAINED + FIXED


def preparation():
    frozen = json.loads(zlib.decompress(Path("results/response/training.zlib").read_bytes()))
    policies = frozen["policies"]
    require(set(policies) == set(TRAINED) and
            Path("model/response.json").read_bytes() == pack(policies["final"]), "models")
    # Nearest retrieved successful lag, scaled by order, using only training records.
    # For each task keep the optimal row first reached in the chronological run.
    memory = []
    for _,_,_,n,_,(base,_,observed,_) in frozen["episodes"]:
        if observed and observed[-1][-1] < base:
            t,_,p,_,_ = next(x for x in observed if x[-1]==observed[-1][-1])
            memory.append((n,p,t))
    return policies, tuple(memory)


def price(choices, row):
    return min((cost,a.p,u) for a in choices for cost,u in [after(a,row)])


def prepare(last, cap):
    first, options = actions(last,cap)
    known = [a for a in options if a.time == 0]
    base = first
    if known:
        c,p,u = price(known,(1,))
        if c < base.reads:
            base = compile_program(last,p,0,u,(1,))
    groups = defaultdict(list)
    for a in options:
        if a.time and a.lower < base.reads:
            groups[a.time].append(a)
    return first,base,dict(groups)


def reference(action):
    """Evaluate a shifted copy of the terminal taps as an unobserved row."""
    return after(action, action.terminal[-action.time-1:])[0]


def activation(numerator):
    """Integer approximation to 10^9 tanh(numerator / 2560000).

    Approximate exp(|x|/64) by twelve Taylor terms after the constant
    and seven squarings to recover exp(2|x|). Positive divisions floor.
    """
    unit = 10**18
    a = min(abs(numerator),16*2560000)*unit//(64*2560000)
    v = unit
    for divisor in range(12,0,-1):
        v = unit+(v*a)//(unit*divisor)
    for _ in range(7):
        v = v*v//unit
    answer = ((v-unit)*10**9+(v+unit)//2)//(v+unit)
    return -answer if numerator<0 else answer


def neural(spec, features):
    h, w = spec["hidden"], spec["weights"]
    require(h==8 and spec["scale"]==10000 and len(w)==h*(len(FEATURES)+2), "neural shape")
    pre = [Q*x for x in w[-2*h:-h]]
    for i,v in enumerate(features):
        if v:
            for j in range(h):
                pre[j] += w[h*i+j]*v
    return sum(a*activation(b) for a,b in zip(w[-h:],pre,strict=True))


def ranker(method, trained, n, terminal_tag):
    policies, memory = trained
    if method in TRAINED and method!="neural":
        return key(policies[method])
    if method == "neural":
        return lambda act: neural(policies[method], act.features)
    if method == "retrieve":
        @lru_cache(None)
        def neighbors(p):
            # The nearest training order, then the nearest period. Pool ties.
            best = min((abs(m-n),abs(q-p)) for m,q,t in memory)
            return [(t,m) for m,q,t in memory if (abs(m-n),abs(q-p))==best]
        return lambda a: -min(abs(t*n-m*a.time)*10000//m for t,m in neighbors(a.p))
    if method == "shuffle":
        return lambda a: int.from_bytes(sha256(f"{terminal_tag}/{a.time}".encode()).digest(),"big")
    if method in ("adaptive","forecast"):
        return lambda a: -10000*reference(a)-a.lower

    def value(action):
        x = action.features
        low = -10*x[27]-x[23]
        if method == "strict_floor":
            return -(n+2)*Q*action.lower-x[23]
        if method == "floor":
            return low
        if method == "period":
            return 30*x[7]+low
        if method == "shift":
            return 40*x[41]-20*x[40]-x[27]
        if method == "hybrid":
            return 44*(x[7]+2*x[41])+low-10*x[40]
        raise ValueError(method)
    return value


def ranking(method, trained, last, groups, terminal_tag):
    score = ranker(method,trained,len(last)-1,terminal_tag)
    # Each time gets the best score of its live proposals.
    return {j:max((score(a),-a.p,j) for a in choices) for j,choices in groups.items()}


def play(groups, start, priority, inspect, *, certify, adaptive):
    """No shared observations between either schedules or methods.

    With certify=False optimize the program after one and four purchases.
    With certify=True sort first by lower bound and stop on a proof.
    Adaptive search extrapolates forecast errors on the last four rows.
    """
    left = {j:min(a.lower for a in choices) for j,choices in groups.items()}
    current = start
    path = []
    recent = []
    while left and (certify or len(path)<4):
        left = {j:lb for j,lb in left.items() if lb < current}
        if not left:
            break
        def preference(t):
            s,neg,j = priority[t]
            if adaptive:
                # Negative estimated error for nearby lags. Penalize overoptimism.
                for index, delta in recent:
                    s -= (2500*delta)//(1+abs(index-t))
            return (-left[t] if certify else 0, s, neg, j)
        t = max(left,key=preference)
        del left[t]
        value = inspect(t)
        if adaptive:
            estimate = (-priority[t][0])//10000
            recent = (recent+[(t,value-estimate)])[-4:]
        current = min(current,value)
        path.append(t)
    return path


def winner(base, table, path):
    """Strict updates only. Retain the first equally short program."""
    best = (base.reads,base.time,base.period,base.scale)
    for t in path:
        cost,p,u = table[t]
        if cost < best[0]:
            best = cost,t,p,u
    return list(best)


def materialize(matrix, record):
    cost,t,p,u = record
    answer = compile_program(matrix[-1],p,t,u,None if t<0 else matrix[t])
    require(answer.reads==cost and dict(answer.taps)[len(matrix)-1]==u,
            "failed synthesis")
    return answer


def trial(matrix, cap, trained, timer=None):
    """Set up an immutable price simulator, then give each policy a private view."""
    import time
    last = matrix[-1]
    tag = sha256(pack(last)).hexdigest()
    start = time.process_time_ns()
    initial,base,groups = prepare(last,cap)
    prepared = time.process_time_ns()-start
    # These outcomes are hidden from the ranking policies. Hash and replay
    # the complete table so an evaluator can check unvisited rows as well.
    table = {t:price(options,matrix[t]) for t,options in groups.items()}
    floor = {t:min(a.lower for a in options) for t,options in groups.items()}
    optimal = min([base.reads]+[v[0] for v in table.values()])
    required = {j for j,lb in floor.items() if lb < optimal}
    oracle = len(required)+int(optimal<base.reads and not any(table[j][0]==optimal for j in required))
    out = {}
    for method in METHODS:
        start = time.process_time_ns()
        priority = ranking(method,trained,last,groups,tag)
        paths = []
        for cert in (False,True):
            seen = set()
            def read(j):
                require(j in groups and j not in seen,"invalid purchase")
                seen.add(j)
                return table[j][0]
            path = play(groups,base.reads,priority,read,certify=cert,adaptive=method=="adaptive")
            require(set(path)==seen and len(path)==len(seen),"accounting")
            paths.append(path)
        spent = time.process_time_ns()-start
        if timer is not None:
            timer[method] += spent
        first,full = paths
        specs = [winner(base,table,indices) for indices in (first[:1],first,full)]
        require(specs[-1][0]==optimal and len(full)>=oracle,"failed certification")
        for spec in specs:
            materialize(matrix,spec)
        out[method] = [first, full, specs]
    if timer is not None:
        timer["preparation"] += prepared
    return [initial.reads, [base.reads,base.time,base.period,base.scale], optimal, oracle,
            [[j,floor[j],*table[j]] for j in sorted(table)], out]
