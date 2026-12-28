"""Locked one-shot, calibrated and curve comparisons. Standard library only."""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from math import comb, lcm
from pathlib import Path
from time import process_time
import json
import sys
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from algofoundry.calibrated_layouts import CHANNELS, Instrument, pooled
from algofoundry.cancellation import coefficients, require, transition
from tools.reduction_lock import attempt, history as locked
from algofoundry.cancellation_net import deploy
from algofoundry.probe_layouts import Grid

ARCHIVE = Path("results/reduction")
MODES = ("learned", "initial", "field", "normalized", "second", "words", "last", "reverse", "no_prediction",
         "neural", "snapped", "lookup", "position_shift", "magnitude", "random", "feedback", "classical")
N = 64
STAGES = ("sparse", "diffuse", "polynomial", "rational")


def canonical(x):
    return (json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()


def digest(data):
    return sha256(data).hexdigest()


class Draw:
    def __init__(self, seed, label):
        self.root = f"{seed}/{label}"
        self.t = 0

    def take(self, n):
        raw = sha256(f"{self.root}/{self.t}".encode()).digest()
        self.t += 1
        return int.from_bytes(raw, "big") % n

    def signed(self):
        return (-2, -1, 1, 2)[self.take(4)]

    def sample(self, n, k):
        pool = list(range(n))
        return [pool.pop(self.take(len(pool))) for _ in range(k)]


def design(seed, family, case):
    name = f"{family}-{case:02d}"
    f = Draw(seed, name)
    shift = case >= N//2
    if family in ("sparse", "diffuse"):
        m = (4, 6)[case % 2] if shift else (2, 4)[case % 2]
        k = (10 if shift else 7)+f.take(2)
        d = m+k
        D = sum(1 << j for j in f.sample(d, m))
        if family == "sparse":
            changes = [[0]*(k+1) for _ in CHANNELS]
            for i in range(k+1):
                changes[f.take(len(CHANNELS))][i] = f.signed()
            # Make a panel with one responsive instrument at each size.
            taps = [[sum((-1)**(j-i)*comb(j,i)*v[i] for i in range(j+1))
                     for j in range(k+1)] for v in changes]
        else:
            # The first column guards against a blank panel, without
            # assigning a distinguished sensor in advance.
            taps = [[f.take(5)-2 for _ in range(k+1)] for _ in CHANNELS]
            if any(all(sum(comb(i,j)*z[j] for j in range(i+1)) == 0 for z in taps)
                   for i in range(k)):
                taps[f.take(len(taps))] = [1]*(k+1)
        return [name, d, m, D, taps]
    n = (24+f.take(9)) if shift else (7+f.take(6))
    p, q = ((2,11), (11,2), (1,7), (7,1))[case % 4] if shift else (
        (2,5), (5,2), (1,4), (4,1))[case % 4]
    signals = [[f.take(19)-9 for _ in range(n+1)] for _ in CHANNELS]
    density = [1]*(n+1) if family == "polynomial" else [1+f.take(17) for _ in range(n+1)]
    return [name, p, q, density, signals]


def weights():
    training = json.loads(Path("results/cancellation/training.json").read_bytes())
    group = training["growing"]
    rules = dict(learned=json.loads(Path("model/cancellation.json").read_bytes()),
                 initial=group["programs"][0])
    for index, name in enumerate(("field", "second")):
        rules[name] = group["programs"][group["checkpoints"][index]["program"]]
    for name, key in (("words", "words_only"), ("last", "expanded_only"),
                      ("reverse", "reverse"), ("no_prediction", "no_prediction")):
        rules[name] = training[key]["programs"][-1]
    memory = [(tuple(x), tuple(trials[-1][:2])) for _, x, trials, _ in group["history"]]
    return rules, memory


def shifted(w):
    return w[1:]+w[:1]


def bank():
    rules, memory = weights()
    neural = json.loads(Path("model/cancellation-net.json").read_bytes())

    @lru_cache(maxsize=1024)
    def row(mode, n, p, q):
        if mode in rules:
            return coefficients(rules[mode], n, p, q)
        if mode in ("neural", "snapped"):
            return deploy(neural, n, p, q, mode == "snapped")
        if mode == "normalized":
            # Apply the early weights at the same proportion, on their
            # observed scale. This is a supplied input representation.
            left, right = Fraction(3*p, p+q), Fraction(3*q, p+q)
            w = [Fraction(1)]
            for i in range(n):
                a, b = transition(rules["field"], (n,i,left,right))
                require(a*b > 0, "normalization failed")
                w.append(w[-1]*Fraction(a,b))
            m = lcm(*(v.denominator for v in w))
            return tuple(int(v*m) for v in w)
        if mode == "position_shift":
            return shifted(coefficients(rules["learned"], n, p, q))
        if mode == "lookup":
            w = [Fraction(1)]
            for i in range(n):
                def distance(lesson):
                    (d, j, a, b), _ = lesson
                    return (abs(Fraction(2*i+1, 2*n)-Fraction(2*j+1, 2*d))
                            + abs(Fraction(p,p+q)-Fraction(a,a+b)), abs(n-d))
                _, (a, b) = min(memory, key=distance)
                w.append(w[-1]*Fraction(a, b))
            u = lcm(*(v.denominator for v in w))
            return tuple(int(x*u) for x in w)
        return None
    return row


def pair_reduce(z, p, q):
    while len(z) > 1:
        z = [p*a+q*b for a, b in zip(z,z[1:])]
    return z[0]


def ranking(row, mode, n, p, q, traces, salt, feedback=()):
    if mode == "random":
        return tuple(CHANNELS[j] for j in Draw(salt, str(n)).sample(len(CHANNELS),len(CHANNELS)))
    w = row(mode, n, p, q)
    failed, hit = Counter(), Counter()
    for _, v, h in feedback:
        (hit if h else failed)[v] += 1

    def key(v):
        z = traces[CHANNELS.index(v)][:n+1]
        if mode == "feedback":
            return (-Fraction(hit[v]+1, hit[v]+failed[v]+2), -sum(abs(x) for x in z))
        if mode == "magnitude":
            return -sum(abs(x) for x in z)
        if mode == "classical":
            return -abs(pair_reduce(z, p, q))
        return -abs(sum(x*y for x,y in zip(z, w, strict=True))) if w else 0

    return tuple(sorted(CHANNELS, key=key))


def layout(row, seed, spec):
    name, d, m, D, taps = spec
    ins = Instrument.make(d, m, taps)
    k = d-m
    budget = m*(((d+m-1)//m-1).bit_length()+2)
    a = {}

    def count(j, v, avoid):
        h = ins.baseline(j, v)
        if not avoid:
            return h
        n = k-j
        if v == 1:
            return h-int(n == 0)
        z = taps[CHANNELS.index(v)]
        return h+sum(comb(n,t)*z[t] for t in range(n+1))

    def target(A, v):
        return count(A.bit_count(), v, not (A & D))

    def control(j, v):
        # A reference with the same signature, known marks and a disjoint pool.
        reference = (1 << m)-1
        A = ((1 << j)-1) << m
        require(0 < A < (1 << d), "invalid control pool")
        return count(A.bit_count(), v, not (A & reference))

    for mode in MODES:
        def choose(n, z, seen):
            return ranking(row, mode, n, 1, 1, z, seed+"/"+name, seen)
        for checked in (False, True):
            log = []
            sides, entries, exact = pooled(ins, choose, target, control if checked else None, log)
            charged = len(log)
            trials = sum(x[0] != "control" for x in log)
            require(trials <= budget and charged <= budget + len(CHANNELS)*((d+m-1)//m),
                    "trial budget")
            require((entries == ins.target) == exact and
                    (not exact or sides == Grid(d, m).shape(((1 << d)-1) ^ D)), "wrong layout")
            require(not checked or exact, "wrong certified layout")
            a[mode+("-paid" if checked else "-blind")] = [int(exact), entries, trials, charged, log]
    return [ins.R, ins.capacity, ins.target, a]


def curve(row, seed, spec):
    name, p, q, density, signals = spec
    n = len(density)-1
    physical = [[x*y for x,y in zip(v,density,strict=True)] for v in signals]
    truth = [abs(pair_reduce(z,p,q)) for z in physical]
    require(max(truth)>0, "zero curve set")
    selected = {}
    for mode in MODES:
        for lifted in (False, True):
            order = ranking(row, mode, n, p, q, physical if lifted else signals, seed+"/"+name)
            j = CHANNELS.index(order[0])
            selected[mode+("-weighted" if lifted else "-raw")] = [j, int(truth[j] == max(truth))]
    return [truth, selected]


def census(seed, development=False, journal=None):
    row = bank()
    inputs, histories = [], {}
    totals = {}
    for family in STAGES:
        for i in (0, 1, N-2, N-1) if development else range(N):
            item = design(seed, family, i)
            name = item[0]
            inputs.append(item)
            if journal:
                journal(["spec",name,digest(canonical(item))])
            receipt = layout(row, seed, item) if family in STAGES[:2] else curve(row, seed, item)
            histories[name] = receipt
            if journal:
                journal(["solved",name,digest(canonical(receipt))])
            for which in (family, family+("-shift" if i >= N//2 else "-regular")):
                group = totals.setdefault(which, {})
                for method, values in receipt[-1].items():
                    stat = group.setdefault(method, Counter())
                    if family in STAGES[:2]:
                        exact, h, tests, bill, _ = values
                        stat.update(tasks=1, exact=exact, entries=h, target=tests, calls=bill)
                    else:
                        j, exact = values
                        stat.update(tasks=1, exact=exact, calls=1,
                                    retained_ppm=10**6*receipt[0][j]//max(receipt[0]))
    require(len({digest(canonical(v[1:])) for v in inputs}) == len(inputs), "repeated physical task")
    packed = zlib.compress(canonical(dict(inputs=inputs, histories=histories)), 9)
    return dict(seed=seed, cases=len(inputs), tasks=digest(canonical(inputs)),
                transcript=digest(packed), totals=totals), packed


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("--development", action="store_true")
    p.add_argument("--create", action="store_true")
    args = p.parse_args()
    start = process_time()
    if args.development:
        require(not args.create, "development cannot publish")
        data, packed = census("public-development-v1", True)
        print("development", data["tasks"])
    else:
        seed = locked()
        table, trace = ARCHIVE/"study.json", ARCHIVE/"history.zlib"
        if args.create:
            require(not table.exists() and not trace.exists(), "earlier results present")
            with attempt(seed) as journal:
                data, packed = census(seed, journal=journal)
                for path, result in ((table, canonical(data)), (trace, packed)):
                    with path.open("xb") as f:
                        f.write(result)
        else:
            data, packed = census(seed)
        require(table.read_bytes() == canonical(data) and trace.read_bytes() == packed,
                "different census")
    print("cases", data["cases"], "compressed", len(packed), "CPU", process_time()-start)


if __name__ == "__main__":
    main()
