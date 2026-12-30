"""Check perturbations without transforming any training example.

All updates here are in the original coordinates. We compare equal-margin
directions by an explicit secondary ordering, then minimize from the
largest support down. No training, table compiler or tree builder imports.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verification.routed import check, pack
from verification.routed_replay import load_bytes, alphabet, ZERO
from verification.routed_signs import cases, verify_depths


def closure(rays, inputs, order):
    """Resolve ties by signed priority, with no effect on margins."""
    check(sorted(map(abs, order)) == list(range(1,6)), "invalid priority")
    def priority(v):
        return tuple(v[abs(j)-1] if j > 0 else -v[-j-1] for j in order)
    ranks = sorted(range(len(rays)), key=lambda j: priority(rays[j]))

    @lru_cache(None)
    def eligible(w):
        def margin(i):
            return sum(a*b for a,b in zip(w,rays[i],strict=True))
        # Stable sort preserves the tie priority.
        return [j for j in sorted(ranks,key=margin) if margin(j) <= 0]

    @lru_cache(None)
    def fit(support, w):
        for n in range(249):
            for j in eligible(w):
                if j in support:
                    w = tuple(x+y for x,y in zip(w,rays[j],strict=True))
                    break
            else:
                return w
        raise ArithmeticError("margin bound exceeded")

    states = [(frozenset(), ZERO)]
    addresses = {states[0]:0}
    rows = []
    for history,w in states:
        row = []
        for incoming in inputs:
            union = history | incoming
            key = (union,fit(union,w))
            if key not in addresses:
                addresses[key] = len(states)
                states.append(key)
            row.append(addresses[key])
        rows.append(row)
    count = fit.cache_info().misses
    fit.cache_clear()
    eligible.cache_clear()
    return states, rows, count


def bottom_up(states, rows):
    """Merge a state with an already processed residual function if possible.

    Except for self-loops every edge strictly enlarges support. To match an
    old class k, a loop at this state must lead back to k in the old row.
    Every other target already has a minimal class. Matching is sufficient
    by induction on continuation length and necessary by distinguishability
    of all previously processed classes.
    """
    group = [None]*len(states)
    by_output = defaultdict(list)
    table = []
    for i in sorted(range(len(states)), key=lambda j: -len(states[j][0])):
        label = states[i][1]
        check(all(i == j or states[i][0] < states[j][0] for j in rows[i]), "nontrivial cycle")
        def match(k):
            return [k if i == j else group[j] for j in rows[i]]
        same = [k for k in by_output[label] if table[k] == match(k)]
        check(len(same) <= 1, "two indistinguishable classes")
        if not same:
            same.append(len(table))
            by_output[label].append(same[0])
            table.append(match(same[0]))
        group[i] = same[0]
    renumber = {k:j for j,k in enumerate(dict.fromkeys(group))}
    minimal = [[renumber[x] for x in table[k]] for k in renumber]
    return minimal, [renumber[k] for k in group]


def register(rows, depths, counts, registry):
    check(len(rows)==len(depths) and all(type(x) is int for x in depths), "missing depth")
    for row,d in zip(rows,depths,strict=True):
        # Use first matching input index, independent of state numbering.
        shape = tuple(row.index(v) for v in row)
        check(registry.setdefault(shape,d)==d, "inconsistent costs for one partition")
    changes = Counter(depths[i]-depths[j] for i,row in enumerate(rows) for j in row)
    check(pack(sorted(changes.items())) == pack(counts), "incorrect edge counts")
    return [(i,t,j) for i,row in enumerate(rows) for t,j in enumerate(row) if depths[i]<depths[j]]


def verify(report):
    model,log = load_bytes()
    signs = json.loads(Path("results/routed/signs.json").read_bytes())
    rays,inputs,tasks = alphabet(model,log)
    words, outcomes = cases(model,log,signs)
    variants = report["variants"]
    priorities = [tuple(r["order"]) for r in variants]
    full = {tuple(s*i for i,s in enumerate(seq,1)) for seq in product((-1,1),repeat=5)}
    check(len(variants)==len(set(priorities))==39 and set(priorities[:32])==full, "missing control")
    check(priorities[0]==(1,2,3,4,5) and set(report["controls"])=={"uncompressed","support"},
          "wrong reference")
    registry, violating = {}, set()
    for n,(record,order) in enumerate(zip(variants,priorities,strict=True)):
        states, rows, fits = closure(rays,inputs,order)
        check((len(states),fits)==(record["pairs"],record["fits"]), "wrong closure")
        table, index = bottom_up(states, rows)
        check(sha256(pack(table)).hexdigest()==record["edges"], "different minimal transitions")
        depth = record["depth"]
        if n==0:
            check(table==model["machines"]["weights"]["transitions"] and
                  depth==signs["strict"]["weights_state"], "unmatched baseline")
            supports = list(dict.fromkeys(h for h,_ in states))
            keys = {h:i for i,h in enumerate(supports)}
            passive = [[keys[h|task] for task in inputs] for h in supports]
            for name,moves in (("uncompressed",rows),("support",passive)):
                costs,counts = report["controls"][name]
                check(not register(moves,costs,counts,registry), "unexpected control increase")
        rises = register(table, depth, record["changes"], registry)
        if rises:
            violating.add(order)
            print("increasing priority",order,"edges",rises)
        if order==(1,-2,3,4,5):
            # Prove both increases reachable from the same one-task prefix.
            check((depth[0],len(set(table[0])))==(7,21),"initial depth and branching")
            first = rows[0][tasks.index((1,2,2))]
            paths = []
            for triple in ((2,1,4),(4,2,5)):
                t = tasks.index(triple)
                last = rows[first][t]
                i,j = index[first],index[last]
                check((depth[i],depth[j])==(6,7), "missing witness")
                check(states[first][1]==(-1,1,0,1,0) and states[last][1]==(-2,1,-1,0,-2),
                      "wrong tie witness weights")
                check(len(set(table[i]))==18 and len(set(table[j]))==(12 if t==5 else 13),
                      "witness branching")
                paths.append((i,t,j))
                print("after (1,2,2)",states[first][1],"then",triple,states[last][1],
                      "successors",len(set(table[i])),len(set(table[j])))
            check(paths==rises, "unaccounted increases")
    check(violating=={(1,-2,3,4,5),(-1,-2,-3,-4,5),(-5,-4,-3,-2,-1)}, "changed failures")
    check(len(registry)==report["distinct"]==910,"wrong count of partitions")
    goals = [(*shape,None) for shape in registry]
    verify_depths(words,outcomes,{"rows":goals},{"strict":{"rows":list(registry.values())}})
    print("Verified",len(variants),"orders and two controls")
    sizes = [len(v["depth"]) for v in variants[:32]]
    print("Fixed priorities, 32 orientations, state range",min(sizes),max(sizes))


if __name__ == "__main__":
    data = Path("results/routed/sign-ties.json").read_bytes()
    report = json.loads(data)
    check(pack(report)==data,"noncanonical record")
    verify(report)
