"""Compare rank acquisition policies with the same small integer program prior."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import combinations_with_replacement, product
from math import gcd
from pathlib import Path
from time import process_time
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.cancellation import Space, basis, primitive, require, transition
from bench.cancellation_train import COURSE, canonical


def laboratory():
    for stage, (name, test, settings, last) in enumerate(COURSE):
        for p, q in settings:
            for n in range(2, last+1):
                for i in range(n):
                    yield stage, (n, i, p, q), test


def expressions(features, limit):
    """Nonzero integer forms in the monomials with first value positive."""
    width = len(features[0])
    for cost in range(1, limit):
        for indices in combinations_with_replacement(range(width), cost):
            for signs in product((-1, 1), repeat=cost):
                if any(indices[j] == indices[j-1] and signs[j] != signs[j-1]
                       for j in range(1, cost)):
                    continue
                row = [0]*width
                for i, s in zip(indices, signs):
                    row[i] += s
                if sum(x*y for x, y in zip(row, features[0])) <= 0:
                    continue
                vals = tuple(sum(x[i]*s for i, s in zip(indices, signs)) for x in features)
                if 0 in vals:
                    continue
                yield cost, tuple(row), vals


def prior(features, limit=4):
    """Programs are distinct coefficient pairs, including observational ties."""
    groups = defaultdict(list)
    for cost, w, vals in expressions(features, limit):
        signs = tuple(v > 0 for v in vals)
        groups[cost, signs].append((w, tuple(map(abs, vals))))
    pairs = []
    for (a, signs), left in groups.items():
        for b in range(1, limit+1-a):
            for x in left:
                for y in groups.get((b, signs), ()):
                    if gcd(*x[0], *y[0]) == 1:
                        pairs.append((x, y))
    def description(pair):
        w = pair[0][0]+pair[1][0]
        return sum(map(abs, w)), sum(bool(v) for v in w), w
    return sorted(pairs, key=description)


def constraint(features, a, b):
    return [b*x for x in features]+[-a*x for x in features]


def independent(space, row):
    for col, old in sorted(space.table.items()):
        if row[col]:
            row = primitive([x*old[col]-y*row[col] for x, y in zip(row, old)])
    return any(row)


def distribution(population, j):
    hist = Counter()
    for (_, top), (_, bottom) in population:
        x, y = top[j], bottom[j]
        v = gcd(x, y)
        hist[x//v, y//v] += 1
    return hist


def propose(space, features, population, mode, used):
    """A positive answer gives one new linear equality. A miss only filters the prior."""
    best = None
    for j, x in enumerate(features):
        if j in used:
            continue
        for (a, b), votes in distribution(population, j).items():
            if not independent(space, constraint(x, a, b)):
                continue
            if mode == "gain":
                key = -votes, a+b, j, a
            elif mode == "split":
                key = abs(2*votes-len(population)), a+b, j, a
            elif mode == "ordered":
                key = j, -votes, a+b, a
            else:
                raise ValueError(mode)
            if best is None or key < best[0]:
                best = key, j, a, b, votes
        if mode == "ordered" and best is not None:
            break
    require(best is not None, "no rank-increasing experiment remains")
    return best[1:]


def emit(population):
    x, y = population[0]
    return dict(order=2, weights=primitive(list(x[0]+y[0])))


def train(lab, features, population, mode):
    space = Space(2*len(features[0]))
    used = set()
    records = []
    changes = [emit(population)]
    while len(space.table)+1 < space.width:
        count = len(population)
        j, a, b, votes = propose(space, features, population, mode, used)
        stage, x, test = lab[j]
        n, i, p, q = x
        z = [0]*(n+1)
        z[i:i+2] = [a, -b]
        success = test(z, p, q)
        if success:
            require(space.add(constraint(features[j], a, b)), "dependent measurement")
            used.add(j)
        population = [pair for pair in population if
                      (b*pair[0][1][j] == a*pair[1][1][j]) == success]
        require(population and len(population) == (votes if success else count-votes),
                "no surviving sparse proposal")
        leader = emit(population)
        if changes[-1] != leader:
            changes.append(leader)
        records.append([stage, list(x), a, b, int(success), count, votes,
                        len(space.table), len(changes)-1])
    require(len(space.table)+1 == space.width, "rank deficit")
    return dict(history=records, programs=changes, calls=len(records),
                successes=len(space.table), survivors=len(population))


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("--init", action="store_true")
    args = p.parse_args()
    start = process_time()
    lab = list(laboratory())
    features = [basis(x, 2) for _, x, _ in lab]
    population = prior(features)
    print("prior", len(population), "CPU", process_time()-start, flush=True)
    results = {}
    for mode in ("gain", "split", "ordered"):
        t = process_time()
        result = train(lab, features, population, mode)
        results[mode] = result
        print(mode, result["calls"], len(result["programs"]), result["survivors"],
              "CPU", process_time()-t, flush=True)
    path = Path("results/cancellation/active.json")
    if args.init:
        with path.open("xb") as stream:
            stream.write(canonical(results))
    require(path.read_bytes() == canonical(results), "different active histories")


if __name__ == "__main__":
    main()
