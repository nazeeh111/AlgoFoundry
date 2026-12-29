"""Learned search for sparse selectors on unit lower triangular measurements.

The controller gets the final row only. Each call to inspect(t) buys one
earlier row, independent of the period used to rank it. Once measured,
its best certified program is found for all allowed periods. Only the
training routine needs NumPy. Deployment and certification are integral.
"""
from dataclasses import dataclass
from functools import lru_cache

PRIMES = (3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59,
          61, 67, 71, 73, 79, 83, 89, 97, 101, 103, 107, 109, 113, 127)
Q = 256
FEATURES = (
    "time", "lag", "period", "period_to_lag", "period_divides_lag",
    "period_divides_time", "period_divides_order", "lag_one_period",
    "lag_one", "time_zero", "time_one", "lag_period_less_one",
    "lag_period_plus_one", "order_last_residue", "time_second_residue",
    "period_above_order", "lag_two_periods", "pivot_zero", "pivot_can_cancel",
    "pivot_distance", "scale_distance", "pivot_unit", "pivot_two",
    "support_to_base", "excess_density", "density", "tail", "floor", "room",
    "prefix_density", "suffix_density", "overlap_left", "overlap_right",
    "scaled_matches", "match_count", "unscaled_matches", "identity_overlap",
    "scaled_overlap", "identical_support", "exact_match", "forecast_excess",
    "forecast_gain", "forecast_hits_floor", "best_period", "tail_one",
    "floor_one", "prefix_share",
)


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def validate(row, n):
    require(n >= 0 and len(row) == n+1 and row[-1] == 1 and
            all(type(x) is int for x in row), "expected a monic integer row")


def valid(a, p):
    """The nonzero target symbol cannot coincide with an earlier symbol."""
    return min((a*h)%p for h in (-2, -1, 1, 2)) > 2


@lru_cache(None)
def table(p):
    require(p in PRIMES and p >= 11, "unsupported period")
    return (tuple(a for a in range(1,p) if valid(a,p)),
            tuple(-pow(a,-1,p)%p if a else 0 for a in range(p)))


@dataclass(frozen=True, order=True)
class Program:
    reads: int
    period: int
    time: int
    scale: int
    taps: tuple

    def __post_init__(self):
        require(self.period in PRIMES+(4,) and type(self.period) is int
                and type(self.time) is int and type(self.scale) is int
                and 0 < self.scale < self.period, "bad setting")
        if self.time == -1:
            require(self.scale == 1, "invalid exact scaling")
        else:
            require(self.time >= 0 and self.period in PRIMES and valid(self.scale, self.period),
                    "invalid residual signal")
        require(type(self.reads) is int and self.reads == len(self.taps) > 0 and
                all(type(i) is int and type(x) is int and i>=0 and 0<x<self.period
                    for i,x in self.taps) and
                [i for i,_ in self.taps] == sorted(set(i for i,_ in self.taps)),
                "invalid tap list")

    def check(self, last, earlier=None):
        """Verify a proposed filter against the two measured rows, before use."""
        n = len(last)-1
        validate(last, n)
        if self.time == -1:
            require(earlier is None, "unexpected calibration")
            earlier = ()
        else:
            require(self.time < n and earlier is not None, "missing earlier row")
            validate(earlier, self.time)
        expected = tuple((i, c) for i,v in enumerate(last)
                         if (c := (self.scale*v + (earlier[i] if i<len(earlier) else 0))%self.period))
        require(self.taps == expected, "incorrect program")
        return self

    def select(self, read):
        """Execute on a promised input after checking or compiling the program."""
        values = None
        for i, weight in self.taps:
            row = read(i)
            if values is None:
                values = [0]*len(row)
            require(len(row) == len(values) >= 2 and all(type(v) is int for v in row),
                    "invalid measurement vector")
            for j, v in enumerate(row):
                values[j] += weight*v
        p = self.period
        scores = [min(x%p, (-x)%p) for x in values]
        best = max(scores)
        require(best > 0 and scores.count(best) == 1, "input violates selection promise")
        return scores.index(best)


def compile_program(last, p, t=-1, scale=1, earlier=None):
    taps = []
    for i, x in enumerate(last):
        v = (scale*x+(earlier[i] if i <= t else 0))%p
        if v:
            taps.append((i, v))
    return Program(len(taps), p, t, scale, tuple(taps)).check(last, earlier)


@dataclass(frozen=True)
class Action:
    """Information available before any earlier row has been read."""
    time: int
    p: int
    tail: int
    lower: int
    terminal: tuple
    features: tuple


def encode(n, j, p, tail, support, z, base):
    lag = n-j
    pivot = z[j]
    aff = table(p)[1][pivot]
    safe = valid(aff,p)
    left = right = shared = agree = common = 0
    for x,y in zip(z,z[lag:]):
        left += x != 0
        right += y != 0
        if x and y:
            shared += 1
            agree += (aff*x+y)%p == 0
            common += x == y
    prediction = tail + left+right-shared-agree
    lower = tail+int(not safe)

    def f(a,b):
        return (a*Q+b//2)//b

    x = (f(j,n), f(lag,n), f(p,n), min(3*Q, f(p,lag)), Q*(lag%p == 0),
         Q*(j%p == 0), Q*(n%p == 0), Q*(lag == p), Q*(lag == 1), Q*(j == 0),
         Q*(j == 1), Q*(lag == p-1), Q*(lag == p+1), Q*(n%p == p-1),
         Q*(j%p == 1), Q*(p > n), Q*(lag == 2*p), Q*(pivot == 0), Q*safe,
         f(min(pivot,p-pivot),p), f(min(aff,p-aff),p), Q*(min(pivot,p-pivot) == 1),
         Q*(min(pivot,p-pivot) == 2), f(support,base), f(support-base,n),
         f(support,n+1), f(tail,base), f(lower,base), Q*(base-lower),
         f(left,j+1), f(right,j+1), f(shared,left+1), f(shared,right+1),
         f(agree,shared+1), Q*agree, f(common,shared+1), Q*(common == shared),
         Q*(agree == shared and safe), Q*(shared == left == right),
         Q*(agree == left == right), f(prediction-base,base),
         Q*(prediction < base and safe), Q*(prediction == lower and safe),
         Q*(support == base), Q*(tail == 1), Q*(lower == 1), f(support-tail,support))
    require(len(x) == len(FEATURES), "feature shape")
    return Action(j,p,tail,lower,z,x)


def actions(last, cap=59):
    """Return exact baseline and options that could improve its read count."""
    n = len(last)-1
    validate(last, n)
    require(n > 0 and type(cap) is int and 11 <= cap <= PRIMES[-1], "invalid bounds")
    periods = sorted([4]+[p for p in PRIMES if p <= cap])
    grids = {p:tuple(x%p for x in last) for p in periods}
    sizes = {p:len(z)-z.count(0) for p,z in grids.items()}
    base, m = min((v,p) for p,v in sizes.items())
    initial = compile_program(last,m)
    out = []
    for p, z in grids.items():
        if p<11:
            continue
        tail = 0
        inv = table(p)[1]
        for j in reversed(range(n)):
            tail += z[j+1] != 0
            if tail >= base:
                break
            if tail+int(not valid(inv[z[j]],p)) < base:
                out.append(encode(n,j,p,tail,sizes[p],z,base))
    return initial, tuple(out)


def after(option, row):
    """A frequency table evaluates all admissible scales in one pass."""
    p, t = option.p, option.time
    validate(row,t)
    scales, inverse = table(p)
    hist = [0]*p
    zeros = 0
    for x, raw in zip(option.terminal, row):
        y = raw%p
        if x:
            hist[(y*inverse[x])%p] += 1
        elif not y:
            zeros += 1
    u = max(scales, key=hist.__getitem__)
    price = option.tail+(t+1)-zeros-hist[u]
    require(price >= option.lower, "violated lower bound")
    return price, u


def key(model):
    require(type(model) is dict and set(model) == {"features","weights","scale"}
            and model["features"] == list(FEATURES) and model["scale"] == 10000
            and type(model["weights"]) is list and len(model["weights"]) == len(FEATURES)
            and all(type(v) is int and abs(v) <= 1000000 for v in model["weights"]),
            "invalid policy")
    w = tuple(model["weights"])
    return lambda a: sum(u*v for u,v in zip(a.features,w,strict=True))


def order(options, rank):
    """The highest ranked period at each time places the entire row."""
    sorted_actions = sorted(options, key=lambda a:(-rank(a), a.p, -a.time))
    return tuple(dict.fromkeys(a.time for a in sorted_actions))


def search(last, inspect, model, budget=1, cap=59):
    """Buy at most budget rows. Log every purchase and the incumbent program."""
    require(type(budget) is int and budget >= 0, "query budget")
    incumbent, options = actions(last,cap)
    agenda = order(options,key(model))
    bins = {}
    for act in options:
        bins.setdefault(act.time, []).append(act)
    log = []
    for t in agenda:
        if len(log) == budget:
            break
        if min(a.lower for a in bins[t]) >= incumbent.reads:
            continue
        row = inspect(t)
        best = min((cost,a.p,u) for a in bins[t] for cost,u in [after(a,row)])
        if best[0] < incumbent.reads:
            incumbent = compile_program(last,best[1],t,best[2],row)
        log.append((t,best,incumbent.reads))
    return incumbent, log
