"""Reconstruct the state space and prove minimality without importing the learner.

All earlier comparison sets are derived from the symbol model. Unlike the
compiler this checker tests all equality patterns, scans every eligible
margin on each distinct replay call and distinguishes states backwards.
"""
from collections import Counter, deque
from functools import lru_cache
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path
import json
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verification.routed import check, difference, pack
from verification.routed_stream import comparisons, lines

ROOT = Path("results/routed")
MODEL = Path("model/routed-replay.json")
ZERO = (0,)*5
MODES = ("weights", "advice", "success")


def load_bytes():
    raw = MODEL.read_bytes()
    check(sha256(raw).hexdigest() == "d6dc27c57998f43247b0896f56770f5ddd6fce6166a7c4ca2ea7cc20a7886ed6",
          "wrong transducer")
    dec = zlib.decompressobj()
    history = dec.decompress((ROOT/"replay.zlib").read_bytes(), 2**20)
    check(dec.eof and not dec.unused_data and not dec.unconsumed_tail, "damaged replay archive")
    models, log = json.loads(raw), json.loads(history)
    check(pack(models) == raw and pack(log) == history, "noncanonical record")
    return models, log


def alphabet(model, log):
    check(model["mask"] == 31 and log["limit"] == 256, "fit definition")
    check(set(model["machines"]) == set(log["partitions"]) == set(MODES), "output modes")
    observed = {}
    complete = set()
    def project(v):
        return tuple(sorted({difference(a,b,31)[:5] for a,b in comparisons(v)}))
    for v in product(range(1,6), repeat=3):
        if d := project(v):
            observed.setdefault(d, []).append(v)
    for v in lines():
        if d := project(v):
            complete.add(d)
    check(set(observed) == complete and len(complete) == 25, "arbitrary magnitude extension")
    check(sum(map(len, observed.values())) == 54, "solvable tasks")
    def priority(v):
        return max(v), v
    inputs = sorted(complete, key=lambda d: min(map(priority, observed[d])))
    groups = [sorted(observed[d], key=priority) for d in inputs]
    check(pack(groups) == pack(log["groups"]), "missing arithmetic case")
    rays = sorted(set().union(*inputs))
    through_four = [d for d, group in zip(inputs, groups, strict=True) if max(group[0]) <= 4]
    check(len(through_four) == 13 and set().union(*through_four) == set(rays),
          "smaller tasks cover individual differences only")
    optimum = (-6,3,-3,2,-2)
    check(len(rays) == 25 and all(sum(x*y for x,y in zip(d, optimum)) >= 1 and
                                   sum(x*x for x in d) <= 4 for d in rays), "margin bound")
    coding = dict(zip(product((-1,0,1), repeat=5), range(243), strict=True))
    check([[coding[d] for d in task] for task in inputs] == model["alphabet"], "input code")
    return rays, [frozenset(rays.index(d) for d in task) for task in inputs], [g[0] for g in groups]


def replay(log, rays, actions):
    calls = {}
    for union, w, trace in log["fits"]:
        key = union, tuple(w)
        check(key not in calls, "duplicate fit")
        calls[key] = trace
    check((len(calls), sum(map(len,calls.values()))) == (5166,29290), "fit census")

    @lru_cache(None)
    def fit(support, before):
        name = sum(1 << i for i in support)
        history = calls.pop((name,before))
        check(len(history) <= 256, "update cap")
        w = before
        for j in range(len(history)+1):
            gap, v = min((sum(a*b for a,b in zip(w,rays[i])), rays[i]) for i in support)
            if j == len(history):
                check(gap > 0, "incomplete fit")
                return w, j
            check(gap <= 0 and history[j] == rays.index(v), "invalid weight update")
            w = tuple(x+y for x,y in zip(w,v))
        raise AssertionError("unreachable")

    entries = [(frozenset(), ZERO)]
    index = {entries[0]: 0}
    matrix = []
    costs = []
    # List iteration deliberately visits all states appended to the frontier.
    for support, w in entries:
        row, price = [], []
        for step in actions:
            total = support | step
            v, n = fit(total,w)
            target = (total,v)
            if target not in index:
                index[target] = len(entries)
                entries.append(target)
            k = index[target]
            check((k == len(matrix) and n == 0) or len(total) > len(support), "nontrivial cycle")
            row.append(k)
            price.append(n)
        matrix.append(row)
        costs.append(price)
    expected = [[sum(1 << i for i in used), list(w)] for used,w in entries]
    check(not calls and expected == log["states"], "unreachable archive item")
    check(len(entries) == 1847 and len({s for s,_ in entries}) == 710, "closure size")
    check(sha256(pack(matrix)).hexdigest() == log["edges_digest"], "different successors")
    return entries, matrix, costs


def price(entries, matrix, costs):
    """Each proper edge increases the number of known constraints."""
    best = [None]*len(entries)
    for i in sorted(range(len(entries)), key=lambda j: len(entries[j][0]), reverse=True):
        candidates = [(0,())]
        for j,target in enumerate(matrix[i]):
            if i != target:
                total, course = best[target]
                candidates.append((costs[i][j]+total, (j, *course)))
        best[i] = max(candidates)
    check(max(map(max,costs)) == 33 and best[0][0] == 47, "peak updates")
    return best[0][1]


def distinguish(labels, moves):
    """Back-propagate separations until every unequal state has a witness."""
    unresolved = {pair for pair in combinations(range(len(labels)), 2) if labels[pair[0]] == labels[pair[1]]}
    sizes = [len(set(labels))]
    while unresolved:
        split = set()
        for i,j in unresolved:
            for a,b in zip(moves[i], moves[j], strict=True):
                if a != b and (min(a,b), max(a,b)) not in unresolved:
                    split.add((i,j))
                    break
        check(split, "equivalent states left in model")
        unresolved -= split
        # At depth k count the least representative in each equivalence class.
        sizes.append(len(labels)-len({b for _,b in unresolved}))
    return sizes


def machines(model, log, entries, matrix):
    w = [v for _,v in entries]
    sign = [(v[2]+v[4] > v[0]) - (v[2]+v[4] < v[0]) for v in w]
    answers = (w, sign, [int(d > 0) for d in sign])
    goal = ([49,101,114,117], [3,24,25], [2,14,15])
    for key, expected, target in zip(MODES,answers,goal,strict=True):
        controller = model["machines"][key]
        outputs, moves = controller["outputs"], controller["transitions"]
        labels = [tuple(x) if key == "weights" else x for x in outputs]
        proof = log["partitions"][key]
        slots = proof["class_ids"]
        check(len(labels) == len(moves) and slots[0] == 0 and
              set(slots) == set(range(len(labels))), "unreachable state")
        for idx, dst, y in zip(slots, matrix, expected, strict=True):
            check(labels[idx] == y and moves[idx] == [slots[t] for t in dst], "not a simulation")
        sizes = distinguish(labels,moves)
        check(sizes == proof["depths"] == target, "incorrect depth bound")
        print(key, "distinct futures", sizes, "largest block with the same output",
              max(Counter(labels).values()))
    check(max(Counter(map(tuple,model["machines"]["weights"]["outputs"])).values()) == 10, "side memory")


def witnesses(model, representatives, word):
    """Ten short histories, all producing the same weights. Two tests suffice."""
    labels, moves = (model["machines"]["weights"][k] for k in ("outputs","transitions"))
    check(all(len(row) == 25 for row in moves), "incorrect alphabet width")
    prefixes = {0: ()}
    todo = deque([0])
    while todo:
        s = todo.popleft()
        for action,next_ in enumerate(moves[s]):
            if next_ not in prefixes:
                prefixes[next_] = (*prefixes[s], action)
                todo.append(next_)
    check(len(prefixes) == len(labels), "unreachable compressed state")
    weight = [-3,2,-1,0,-3]
    options = [(3,1,1), (2,4,1)]
    cases = []
    for i, history in prefixes.items():
        if labels[i] == weight:
            future = [labels[moves[i][representatives.index(v)]] for v in options]
            cases.append([[representatives[h] for h in history], future])
    check(len(cases) == len({pack(b) for a,b in cases}) == 10, "undistinguished histories")
    starts,arrival = [(2,4,1), (2,4,3)], (2,3,4)
    short = []
    for v in starts:
        row = moves[0][representatives.index(v)]
        after = moves[row][representatives.index(arrival)]
        short.append([v,labels[row],labels[after]])
    check(short[0][1] == short[1][1] == [-2,0,-1,1,0] and
          short[0][2] == [-3,2,-2,1,0] and short[1][2] == [-2,2,-1,0,-1], "transfer counterexample")
    return dict(fixed=weight, probes=options, histories=cases, current=arrival, fork=short,
                maximum=[representatives[j] for j in word])


def verify(model, log):
    rays, actions, reps = alphabet(model,log)
    raw, matrix, costs = replay(log,rays,actions)
    word = price(raw,matrix,costs)
    machines(model,log,raw,matrix)
    proof = witnesses(model,reps,word)
    print(len(matrix)*len(actions), "transitions, 33 updates per step and 47 lifetime in the worst case")
    return proof


if __name__ == "__main__":
    from argparse import ArgumentParser
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    proof = verify(*load_bytes())
    if args.record:
        with (ROOT/"replay-witnesses.json").open("xb") as dest:
            dest.write(pack(proof))
    check(pack(proof) == (ROOT/"replay-witnesses.json").read_bytes(), "proof table")
    print("Verified ten distinct memory states and two separating tasks")
