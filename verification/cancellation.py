"""Fresh enumeration of all pulse prices, learned constraints and extrapolations.

No training code is imported. Integer counts for a binary choice with
multiplicities come from direct subsets of positions. A separate rational
elimination certifies that only one quadratic transition line survives.
"""
import json
from hashlib import sha256
from itertools import product
from math import comb, gcd, lcm
from pathlib import Path
from fractions import Fraction


def require(test, note):
    if not test:
        raise ValueError(note)


def design(d, i, a, b, order):
    fields = [d, i, a, b]
    ans = [1]
    if order >= 1:
        ans.extend(fields)
    if order >= 2:
        ans.extend(x*fields[k] for j, x in enumerate(fields) for k in range(j, 4))
    if order >= 3:
        ans.extend(x*fields[k]*fields[h] for j, x in enumerate(fields)
                   for k in range(j, 4) for h in range(k, 4))
    return ans


def pair(current, x):
    v = design(*x, current["order"])
    w = current["weights"]
    require(len(w) == 2*len(v) and all(type(e) is int for e in w) and gcd(*w) == 1,
            "transition shape or scale")
    return tuple(sum(r*t for r, t in zip(v, w[start:start+len(v)]))
                 for start in (0, len(v)))


def rref(mat):
    a = [[Fraction(t) for t in r] for r in mat]
    pivots = []
    for j in range(len(a[0])):
        k = len(pivots)
        if k == len(a):
            break
        pick = next((b for b in range(k, len(a)) if a[b][j]), None)
        if pick is None:
            continue
        a[pick], a[k] = a[k], a[pick]
        divisor = a[k][j]
        a[k] = [v/divisor for v in a[k]]
        for h, row in enumerate(a):
            if h != k and row[j]:
                a[h] = [v-row[j]*b for v, b in zip(row, a[k])]
        pivots.append(j)
    return a, pivots


def certify(weights, matrix):
    a, cols = rref(matrix)
    width = len(weights)
    require(len(cols) == width-1, "underidentified")
    free, = set(range(width)) - set(cols)
    require(weights[free] != 0, "zero representative")
    for j, col in enumerate(cols):
        require(a[j][free]*weights[free] == -weights[col], "incorrect solution")
    # Verify the inductive identity as coefficients in the multivariate
    # polynomial basis, not just by testing more settings.
    sparse = [(j, v) for j, v in enumerate(weights) if v != 0]
    require(sparse == [(8,1), (11,-1), (18,1), (25,1)], "quadratic identity")
    return dict(rank=len(cols), free=free, nonzero=sparse)


def reference(d, i, p, q):
    def weight(j):
        return sum(p**bits.count(0)*q**bits.count(1)
                   for bits in product((0, 1), repeat=d) if sum(bits) == j)
    return weight(i), weight(i+1)


def sequence(n, p, q, first):
    if first:
        yield first
    for total in range(2, 2*n*max(p, q)+1):
        for a in range(1, total):
            if gcd(a, total-a) == 1 and (a, total-a) != first:
                yield a, total-a


def contexts(stage):
    for a, b in (((2,1),(1,2)), ((3,1),(2,3)), ((1,4),(3,2),(4,3)))[stage]:
        for d in range(2, 6 if stage == 0 else 5):
            for i in range(d):
                yield d, i, a, b


def run():
    root = Path("results/cancellation")
    model_file = Path("model/cancellation.json")
    training = json.loads((root/"training.json").read_bytes())
    final = json.loads(model_file.read_bytes())
    orders = {"growing": [0,1,2], "no_prediction": [0,1,2], "words_only": [1,2],
              "expanded_only": [2], "reverse": [2,1,0]}
    require(training.keys() == orders.keys(), "incomplete session set")
    summary = {}
    for name, order in orders.items():
        group = training[name]
        programs = group["programs"]
        require(programs[0] == {"order": 0, "weights": [1, 1]}, "initial condition")
        idx = trials = consumed = 0
        rows = []
        accepted = {}
        stages = []
        history = iter(group["history"])
        for stage, receipt in zip(order, group["checkpoints"], strict=True):
            start = (trials, consumed, idx)
            for x in contexts(stage):
                tag, inputs, purchases, ver = next(history)
                require(tag == stage and tuple(inputs) == x, "training order")
                n, i, p, q = x
                v, w = pair(programs[idx], x)
                first = None
                if v*w > 0 and name != "no_prediction":
                    first = abs(v)//gcd(v, w), abs(w)//gcd(v, w)
                one, two = reference(*x)
                expected = []
                for left, right in sequence(n, p, q, first):
                    success = int(left*one == right*two)
                    expected.append([left, right, success])
                    if success:
                        break
                require(expected == purchases and success, ("pulse price", name, x))
                require(ver in (idx, idx+1), "skipped program")
                if name != "no_prediction":
                    require((ver != idx) == (first != (left, right)), "unexpected update")
                trials += len(expected)
                consumed += 1
                accepted[x] = left, right
                if ver != idx or first != (left, right):
                    for site, (z, y) in accepted.items():
                        a, b = pair(programs[ver], site)
                        require(b and y*a == z*b, ("inconsistent program", ver, site))
                idx = ver
                r = design(*x, 2)
                rows.append([right*t for t in r] + [-left*t for t in r])
            require((receipt["calls"], receipt["contexts"], receipt["updates"]) ==
                    (trials-start[0], consumed-start[1], idx-start[2]), "stage costs")
            require(receipt["program"] == idx
                    and receipt["family"] == ["field", "words", "expanded"][stage], "stage label")
            rank = len(rref(rows)[1])
            require(30 - rank == receipt["dimensions"][2], "wrong rank")
            stages.append(rank)
        require(next(history, None) is None and len(programs) == idx+1, "unlogged event")
        require(programs[-1] == final, "distinct final transition")
        summary[name] = dict(contexts=consumed, pulses=trials, changes=idx, rank=stages)
        if name == "growing":
            identification = certify(final["weights"], rows)
            first = programs[group["checkpoints"][0]["program"]]
            require(first != final and programs[group["checkpoints"][1]["program"]] == final,
                    "false chronology")
            require(pair(first, (2, 0, 1, 1)) == (4, 1) and pair(final, (2, 0, 1, 1)) == (2, 1),
                    "missing counterexample")
    require(final["order"] == 2, "bad degree")
    return dict(program=sha256(model_file.read_bytes()).hexdigest(),
                history=sha256((root/"training.json").read_bytes()).hexdigest(),
                sessions=summary, identification=identification)


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, separators=(",", ":")))
