"""Independent post-study replay using direct row counts and rational polynomials.

The integer neural transitions are from the pre-existing independent verifier.
No imports from the model, planner, sensor simulator or discovery engine.
"""
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256
from itertools import accumulate
from math import comb, lcm
from operator import mul
from pathlib import Path
import json
import runpy
import zlib


ROOT = Path(__file__).resolve().parents[1]
REFERENCE = runpy.run_path(str(ROOT/"verification/reduction_panel.py"))
NEURAL = json.loads((ROOT/"model/cancellation-net.json").read_bytes())
WIDTH = REFERENCE["WIDTH"]


def check(ok, where):
    if not ok:
        raise ArithmeticError(where)


def read_study():
    results = json.loads((ROOT/"results/ratios/study.json").read_bytes())
    paths = ["model/cancellation-net.json", "model/cancellation.json",
             "results/reduction/history.zlib"]
    check(results["inputs"] == {f: sha256((ROOT/f).read_bytes()).hexdigest()
                                for f in paths}, "unrecognized inputs")
    return results


@lru_cache(None)
def predictions(mode, n):
    return tuple(REFERENCE["neural_ratio"](NEURAL, n, i, 1, 1, mode == "snapped")
                 for i in range(n))


def row(mode, n, mask=0):
    if mode == "learned":
        return [comb(n, i) for i in range(n+1)]
    if mode == "field":
        return [comb(n, i) << i for i in range(n+1)]
    r = [F(n-i, i+1) if (mask >> i) & 1 else val
         for i, val in enumerate(predictions(mode, n))]
    partial = list(accumulate(r, mul, initial=F(1)))
    base = lcm(*(x.denominator for x in partial))
    return [int(base*x) for x in partial]


def leakage(weights):
    # Translate by -1 one power at a time, with a common denominator.
    a = [weights[-1]]
    for c in reversed(weights[:-1]):
        a = [c-a[0], *(v-w for v, w in zip(a, a[1:])), a[-1]]
    return F(2*sum(map(abs, a[:-1])), a[-1])


def check_orders(data):
    check(set(data) == {str(i) for i in range(1, 33)}, "orders")
    count = edges = 0
    for n in range(1, 33):
        exact = row("learned", n)
        check(leakage(exact) == 0, "exact row")
        changes = []
        for i in range(n):
            damaged = [v*(2 if j <= i else 1) for j, v in enumerate(exact)]
            changes.append(leakage(damaged))
        for mode in ("neural", "snapped"):
            rec = data[str(n)][mode]
            eta = max(max(q, 1/q) for q in
                      (r*(i+1)/(n-i) for i, r in enumerate(predictions(mode, n))))-1
            check(eta == F(rec["max_factor_increment"]), "factor")
            check(leakage(row(mode, n)) == F(rec["indicator"]), "severity")
            check(leakage(row(mode, n, 1 << (n-1))) == F(rec["last_only"]), "last")
            if n > 10:
                continue
            passed = set()
            for bits in range(2**n):
                if leakage(row(mode, n, bits)) < 1:
                    passed.add(bits)
            count += 2**n
            levels = Counter(bits.bit_count() for bits in passed)
            check([levels[i] for i in range(n+1)] == rec["safe_by_size"], "mask counts")
            check(min(passed, key=lambda m: (m.bit_count(), m)) == rec["best_mask"],
                  "smallest repair")
            order = sorted(range(n), key=lambda i: (-changes[i], i))
            first = next(j for j, m in enumerate(accumulate(
                (1 << i for i in order), initial=0)) if m in passed)
            check(first == rec["first_by_influence"], "marginal order")
            lost = [(v ^ (1 << i), v) for v in range(2**n) if v not in passed
                    for i in range(n) if (v ^ (1 << i)) in passed and v >> i & 1]
            check(len(lost) == rec["lost_certificates"], "harmful changes")
            edges += n*2**(n-1)
            if lost:
                for u, v in sorted(lost):
                    print("lost", n, mode, u, "to", v,
                          float(leakage(row(mode, n, u))), float(leakage(row(mode, n, v))))
    print("Checked both rows through 32,", count, "repair subsets and", edges, "edits")


def scores(n, tapes, mode):
    weights = row(mode, n)
    return [sum(a*b for a, b in zip(weights, t[:n+1], strict=True)) for t in tapes]


def first_choices(expected):
    source = json.loads(zlib.decompress((ROOT/"results/reduction/history.zlib").read_bytes()))
    tally = {}
    for name, d, m, _, tapes in source["inputs"]:
        if not name.startswith("sparse-"):
            continue
        result = source["histories"][name][-1]
        of_size = {}
        for kind, block, width, _ in result["classical-paid"][-1]:
            if kind == "target":
                of_size.setdefault(block.bit_count(), width)
        for j, active in of_size.items():
            n = d-m-j
            if not n:
                continue
            truth = [REFERENCE["add"](v[:n+1]) for v in tapes]
            check(sum(x != 0 for x in truth) == 1 and truth[WIDTH.index(active)] in (-2,-1,1,2),
                  "no unique response")
            for mode in ("learned", "field", "neural", "snapped"):
                test = scores(n, tapes, mode)
                i = max(range(len(test)), key=lambda x: abs(test[x]))
                sensor = next(w for k, size, w, _ in result[mode+"-paid"][-1]
                              if k == "control" and size == j)
                check(WIDTH[i] == sensor, (name, n, mode))
                tally.setdefault(str(n), Counter())[mode] += int(WIDTH[i] == active)
    check({n: dict(a) for n, a in tally.items()} == expected, "counts by size")
    print("First-choice total", dict(sum(tally.values(), Counter())))


def physical(example):
    """Construct distinct row-length lists. Only the constant tail is implicit."""
    _, d, m, D, traces = example["input"]
    check((d, m, D) == (8, 2, 192), "illustration")
    check(traces == [[-2, 4, -8, 16, -32, 62, -114], [0, 0, 0, 0, 0, 1, -5]]
          + [[0]*7 for _ in range(4)], "trace")
    for j in range(7):
        y = scores(j, traces, "learned")
        check(sum(bool(a) for a in y) == 1 and max(map(abs, y)) in (1, 2), "amplitude")
    u = scores(5, traces, "neural")
    check(u[0] > u[1] > 0 and F(u[0], u[1]) == F(
        read_study()["orders"]["5"]["neural"]["indicator"]), "extremal row")

    corr = [-(-1)**i - sum(t[i] for t in traces) for i in range(7)]
    groups = []
    for width, t in zip((*WIDTH, 1), traces+[corr], strict=True):
        plus, minus = max(0, *t), -min(0, *t)
        slots = []
        for j in range(1, example["last_row"]+1, 2):
            if j % width == 0 and all(j % p for p in WIDTH if p != width):
                slots.append(j)
        check(len(slots) >= plus+minus, "missing row")
        groups.append((t, slots[:plus], slots[plus:plus+minus]))
    R = max(j for _, pp, mm in groups for j in pp+mm)
    check(R == example["last_row"], "last row")
    q = 1
    while q < 64*(R+1)*(R+d+2):
        q *= 2
    L = q//2
    # Solve for the length of the constant tail using the empty-support area.
    area = L+sum(4*(R+1-j+d) for j in range(1, R+1))+sum(len(p) for _,p,_ in groups)
    tail = q+2*R*m-area
    check(tail > 2*R*(d-m) and L-4*(R+d)-2 > 2*R*(d-m), "payload arms")

    @lru_cache(None)
    def lengths(s, marked):
        a = [L+int(s == 0)] + [4*(R+1-j+d-s) for j in range(1, R+1)]
        for t, plus, minus in groups:
            for j in plus:
                a[j] += 1
            if marked:
                h = t[s-m]
                for j in (plus if h > 0 else minus)[:abs(h)]:
                    a[j] += 1 if h > 0 else -1
        check(a[-1] >= 1 and all(x >= y for x, y in zip(a, a[1:])), "not lower")
        return a

    @lru_cache(None)
    def contribution(s, marked, width):
        return (sum(lengths(s, marked)[::width]) +
                len(range(width*(1+R//width), R+1+tail, width)))

    for s in range(d):
        for before, after in ((False, False), (False, True), (True, True)):
            if (before and s < m) or (after and s+1 < m):
                continue
            check(all(a >= b for a, b in zip(lengths(s, before), lengths(s+1, after))),
                  "prefix order")

    def price(mask, width, marked=True):
        return sum(contribution(x.bit_count(), marked and x & D == D, width)
                   for x in range(1 << d) if x & mask == 0)
    capacity = q << d
    check(capacity == example["capacity"], "capacity")
    costs = sorted((price(a, 1), a) for a in range(1 << d)
                   if price(a, 1) << a.bit_count() <= capacity)
    check(costs[0] == (example["optimum"], D ^ 255) and costs[1][0] > costs[0][0], "optimum")
    for mode in ("learned", "neural", "snapped"):
        ok, entries, calls, _, log = example["runs"][mode]
        check(entries == costs[1-ok][0] and calls == len(log), "layout score")
        check(log[-1][0] == "verify" and int(log[-1][3] == costs[0][0]) == ok, "verification")
        # Reconstruct the search by splitting lists and following observed bills.
        masks = []
        removed = []
        def positive(pool):
            a = sum(1 << x for x in pool)
            response = scores(d-m-len(pool), traces, mode)
            v = WIDTH[max(range(6), key=lambda i: abs(response[i]))]
            masks.append(["target", a, v, price(a, v)])
            return price(a, v) == price(a, v, False)
        for start in (0, 4):
            block = list(range(start, start+4))
            while block and len(removed) < m and positive(block):
                possible = block[:]
                while len(possible) > 1:
                    cut = len(possible)//2
                    a, b = possible[:cut], possible[cut:]
                    possible = a if positive(a) else b
                removed.append(possible[0])
                block.remove(possible[0])
        a = 255-sum(1 << x for x in removed)
        masks.append(["verify", a, 1, price(a, 1)])
        check(masks == log, mode+" physical readback")
    print("Verified the 256 binary masks, physical readings and two distinct storage prices",
          costs[0][0], costs[1][0])


if __name__ == "__main__":
    data = read_study()
    check_orders(data["orders"])
    first_choices(data["first_choice"])
    physical(data["witness"])
