"""Synthesize a diagnostic program for the fitted replay machine.

Only the five current weights are visible. One trial appends a signed
task and reports the updated weights. The experimenter can also reset
the hidden state to its original value between trials. A reset alone
reveals nothing. The task cost is one regardless of reset or magnitude.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.routed import require
from algofoundry.routed_replay import load
from bench.routed_train import pack

PROGRAM = Path("model/replay-probes.json")
RESULTS = Path("results/routed/probes.json")


def reduce_sets(sets):
    """Drop duplicates and supersets of an earlier necessary condition."""
    essential = []
    for part in sorted(set(sets), key=lambda z: (len(z), tuple(sorted(z)))):
        if not any(prior <= part for prior in essential):
            essential.append(part)
    return essential


def menus(machine):
    """Find the inclusion-minimal sets of tasks separating all distinct states."""
    edges, labels = machine.transitions, machine.outputs

    @lru_cache(None)
    def height(i):
        return max([0]+[1+height(j) for j in set(edges[i]) if j != i])

    levels = list(map(height, range(len(labels))))
    constraints = []
    for a,b in combinations(range(len(labels)), 2):
        if labels[a] == labels[b]:
            tasks = frozenset(k for k,(i,j) in enumerate(zip(edges[a],edges[b],strict=True))
                              if i != j and (i,j) != (a,b))
            require(tasks, "indistinguishable pair")
            constraints.append(tasks)
    conditions = reduce_sets(constraints)
    candidates = [frozenset()]
    for choices in conditions:
        candidates = reduce_sets(current | {j} for current in candidates for j in choices)
    return max(levels), [sorted(s) for s in conditions], [sorted(s) for s in candidates]


def by_weight(machine):
    groups = defaultdict(list)
    for i,w in enumerate(machine.outputs):
        groups[w].append(i)
    return tuple(map(tuple, groups.values()))


def plan(machine, allowed, limit):
    """Find a least-worst-cost tree separately for each observable starting weight."""
    labels, moves = machine.outputs, machine.transitions

    @lru_cache(None)
    def visit(original, current, budget):
        if len(original) == 1:
            return original[0]
        if not budget:
            return None
        tried = set()
        for restart in (False, True):
            source = original if restart else current
            if len(set(source)) < len(source) or (restart and source == current):
                continue
            for j in allowed:
                nxt = tuple(moves[i][j] for i in source)
                if nxt == source or nxt in tried:
                    continue
                tried.add(nxt)
                groups = defaultdict(list)
                for a,b in zip(original,nxt,strict=True):
                    groups[labels[b]].append((a,b))
                branches = []
                for value, pairs in groups.items():
                    prev, after = zip(*pairs)
                    child = visit(prev, after, budget-1)
                    if child is None:
                        break
                    branches.append((value, child))
                else:
                    return (restart, j, branches)
        return None

    policy, prices = [], []
    for ids in by_weight(machine):
        for budget in range(limit+1):
            strategy = visit(ids, ids, budget)
            if strategy is not None:
                policy.append((labels[ids[0]], strategy))
                prices.append(budget)
                break
        else:
            return None
    return prices, policy


def solve():
    m = load()
    height, conditions, sets = menus(m)
    n = len(m.alphabet)
    # Optimize worst-case cost first, then menu size. Resolve ties
    # by the sum of the worst costs over the distinct initial outputs.
    every = tuple(range(n))
    target = next((k for k in range(1,2*height+1) if plan(m,every,k) is not None),None)
    require(target, "need a larger search horizon")
    widths = []
    choices = []
    for width in range(len(sets[0]), n+1):
        options = set()
        for subset in sets:
            if len(subset) > width:
                break
            others = sorted(set(every)-set(subset))
            for extra in combinations(others,width-len(subset)):
                options.add(tuple(sorted((*subset,*extra))))
        winners = []
        for selected in sorted(options):
            r = plan(m,selected,target)
            if r is not None:
                cost, branch = r
                winners.append(selected)
                choices.append((sum(cost),selected,cost,branch))
        widths.append((width,len(options),winners))
        if choices:
            break
    _,selected,cost,tree = min(choices, key=lambda t:t[:2])
    light = []
    for combination in sets:
        if len(combination) != len(sets[0]):
            break
        r = plan(m,combination,target+1)
        require(r, "minimum menu exceeded tested budget")
        light.append((combination,r[0]))
    program = dict(menu=selected, policy=tree)
    report = dict(height=height, conditions=conditions, minimal=sets, options=widths,
                  smallest=light, price=cost, unrestricted=plan(m,every,target)[0])
    return program, report


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.record:
        require(not PROGRAM.exists() and not RESULTS.exists(), "existing probes")
    program, report = solve()
    for out, record in ((PROGRAM,program), (RESULTS,report)):
        data = pack(record)
        if args.record:
            with out.open("xb") as dest:
                dest.write(data)
        require(data == out.read_bytes(), "different strategy or cost")
        print(out, len(data), sha256(data).hexdigest())
    print("Minimal menus by size",dict(Counter(map(len,report["minimal"]))))
    print("Optimal by width",[(n,possible,len(best)) for n,possible,best in report["options"]])
    print("Selected",program["menu"],"group costs",dict(Counter(report["price"])))
