"""Recreate the sparse committee, choices and stopping certificates without importing the learner."""
from collections import Counter
from hashlib import sha256
from itertools import combinations, product
from math import gcd
from pathlib import Path
import json
import runpy

kit = runpy.run_path(str(Path(__file__).with_name("cancellation.py")))
require = kit["require"]


def candidates(rows):
    """Enumerate nonzero supports and positive compositions of the weight mass."""
    def spans(total, size):
        for cuts in combinations(range(1, total), size-1):
            yield tuple(b-a for a, b in zip((0, *cuts), (*cuts, total)))

    pools = {}
    for total in (1, 2, 3):
        forms = []
        for size in range(1, total+1):
            for support in combinations(range(15), size):
                for weights in spans(total, size):
                    for signs in product((1, -1), repeat=size):
                        terms = [(i, a*b) for i, a, b in zip(support, weights, signs)]
                        if sum(rows[0][i]*v for i, v in terms) <= 0:
                            continue
                        values = tuple(sum(x[i]*v for i, v in terms) for x in rows)
                        if 0 in values:
                            continue
                        code = [0]*15
                        for i, v in terms:
                            code[i] = v
                        forms.append((tuple(code), values))
        pools[total] = forms
    for l, r in product(pools, repeat=2):
        if l+r > 4:
            continue
        for (a, left), (b, right) in product(pools[l], pools[r]):
            if gcd(*a, *b) == 1 and all(x*y > 0 for x, y in zip(left, right)):
                yield a+b, left, right


def coefficients(w):
    sign = next(x for x in w if x)
    return {"order": 2, "weights": [v if sign > 0 else -v for v in w]}


def key(w):
    return sum(map(abs, w)), 30-w.count(0), w


def add_basis(matrix, vector):
    """Eliminate left to right using only primitive integer rows."""
    for j in sorted(matrix):
        r = matrix[j]
        if vector[j]:
            v = vector[j]
            vector = [x*r[j]-v*y for x, y in zip(vector, r)]
            g = gcd(*vector)
            if g:
                vector = [x//g for x in vector]
    return vector


def choose(mode, rows, pop, pivots):
    # Reduce the two blocks separately. If their projections on the
    # quotient are proportional, skip that one unsupported experiment.
    arms = []
    m = len(pop)
    for j, v in enumerate(rows):
        a = add_basis(pivots, v + [0]*15)
        b = add_basis(pivots, [0]*15 + v)
        if not any(a) and not any(b):
            continue
        votes = Counter()
        for _, x, y in pop:
            top, bottom = abs(x[j]), abs(y[j])
            div = gcd(top, bottom)
            votes[top//div, bottom//div] += 1
        for (x, y), count in votes.items():
            # The reduced blocks above were normalized separately, so
            # evaluate independence on the combined, unscaled row.
            if not any(add_basis(pivots, [y*z for z in v]+[-x*z for z in v])):
                continue
            if mode == "gain":
                priority = m-count, x+y, j, x
            elif mode == "split":
                priority = abs(m-2*count), x+y, j, x
            elif mode == "ordered":
                priority = j, m-count, x+y, x
            else:
                raise ValueError("unrecognized experiment selector")
            arms.append((priority, j, x, y, count))
        if mode == "ordered" and arms:
            break
    return min(arms)[1:]


def run():
    directory = Path("results/cancellation")
    data = (directory/"active.json").read_bytes()
    actual = json.loads(data)
    require(set(actual) == {"gain", "ordered", "split"}, "mode list")
    final = json.loads(Path("model/cancellation.json").read_bytes())
    lab = [(j, x) for j in range(3) for x in kit["contexts"](j)]
    rows = [kit["design"](*x, 2) for j, x in lab]
    all_forms = sorted(candidates(rows), key=lambda x: key(x[0]))
    require(len(all_forms) == 37429, "prior size")
    out = dict(count=len(all_forms), history=sha256(data).hexdigest(), modes={})
    for mode, item in actual.items():
        pop, matrix, pivots = all_forms, [], {}
        leaders = [coefficients(pop[0][0])]
        position = None
        for t, record in enumerate(item["history"], 1):
            require(len(pivots) < 29, "late stop")
            j, x, y, count = choose(mode, rows, pop, pivots)
            num, site = lab[j]
            left, right = kit["reference"](*site)
            success = x*left == y*right
            if success:
                v = rows[j]
                constraint = [y*e for e in v]+[-x*e for e in v]
                matrix.append(constraint)
                rem = add_basis(pivots, constraint)
                require(any(rem), "dependent equality")
                pivots[next(i for i, h in enumerate(rem) if h)] = rem
            old = len(pop)
            pop = [triple for triple in pop if
                   (y*triple[1][j] == x*triple[2][j]) == success]
            w = coefficients(pop[0][0])
            if w != leaders[-1]:
                leaders.append(w)
            if len(pop) == 1 and position is None:
                position = t
            require(record == [num, list(site), x, y, int(success), old, count, len(pivots),
                               len(leaders)-1], (mode, t, "unreproduced experiment"))
        require(item["programs"] == leaders and leaders[-1] == final and
                len(matrix) == item["successes"] == 29 and len(pop) == item["survivors"] == 1
                and item["calls"] == len(item["history"]), "unverified outcome")
        kit["certify"](final["weights"], matrix)
        out["modes"][mode] = dict(queries=item["calls"], first_singleton=position,
                                  changes=len(leaders)-1, independent_equalities=len(matrix))
        print(mode, out["modes"][mode], file=__import__("sys").stderr, flush=True)
    return out


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, separators=(",", ":")))
