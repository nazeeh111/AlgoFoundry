"""Finite proofs of signed task coverage, transition closure and training costs.

This module uses independent observation and ranking routines. It imports
neither the learner nor the implementation of the streaming policy.
"""
from collections import Counter
from itertools import combinations, permutations, product
from math import gcd
from pathlib import Path
import json
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verification.routed import (FACETS, FEATURES, LEFT, RIGHT, archive, check, difference,
                                 errors, observation_check, pack, ranks, symbols, universe)
from verification.routed_transfer import check_fit

ROOT = Path("results/routed")
ORDER = sorted(range(256), key=lambda m: (m.bit_count(), m))
TASKS = ((1,2,2), (1,3,3), (3,2,2), (4,1,1), (3,1,1))
LEVEL = (1, 2, 2, 3, 4)


def load():
    decoder = zlib.decompressobj()
    data = decoder.decompress((ROOT/"stream.zlib").read_bytes(), 2**20)
    check(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail, "stream archive")
    log = json.loads(data)
    check(pack(log) == data, "transition serialization")
    return log


def primitive(v):
    g = gcd(*v)
    check(g > 0, "zero normal")
    sign = 1 if next(x for x in v if x) > 0 else -1
    return tuple(x*sign//g for x in v)


def lines():
    """All equalities of distinct signed partial sums on the positive orthant."""
    vectors = list(product((-1,0,1), repeat=3))
    planes = set()
    for left, right in combinations(vectors, 2):
        delta = tuple(a-b for a, b in zip(left, right, strict=True))
        if min(delta) < 0 < max(delta):
            planes.add(primitive(delta))

    def pattern(v):
        return frozenset(n for n in planes if sum(x*y for x, y in zip(n, v, strict=True)) == 0)

    # A positive triple lies on no plane, a single plane or a ray at
    # an intersection. Every possible case must have an actual witness.
    cases = {frozenset(), *(frozenset([n]) for n in planes)}
    rays = set()
    for (a,b,c), (d,e,f) in combinations(planes, 2):
        v = primitive((b*f-c*e, c*d-a*f, a*e-b*d))
        if min(v) > 0:
            rays.add(v)
            cases.add(pattern(v))
    witnesses = {}
    for v in product(range(1,9), repeat=3):
        witnesses.setdefault(pattern(v), v)
    check(set(witnesses) == cases and (len(planes), len(rays), len(cases)) == (30,82,113),
          "incomplete equality patterns")
    return witnesses.values()


def comparisons(v):
    book = symbols(v)
    if any(all(book[i] & book[j] for i, j in zip(a, b, strict=True)) for a in LEFT for b in RIGHT):
        return set()

    def code(x):
        return sum(2**i for i, letters in enumerate(book) if x in letters)
    return {(code(x), code(y)) for a, b, _ in LEFT for x in book[a] for y in book[b]}


def classes():
    distinct = set()
    equal = set()
    rejected = 0
    old = [-4,3,-3,2,-2,0,0,0]
    for t, u, v in lines():
        pairs = comparisons((t,u,v))
        check((not pairs) == (t in {u, v, u+v, abs(u-v)}), "signed ambiguity")
        if not pairs:
            rejected += 1
            continue
        distinct.add(frozenset(pairs))
        if u == v:
            equal.add(frozenset(pairs))
        spans = {difference(x,y,31)[:5] for x,y in pairs}
        decisive = t == 3*u == 3*v
        check((FACETS[0] in spans) == decisive, "quiet ordering")
        check((FACETS[2] in spans) == (t == 2*v), "C overlap")
        check((FACETS[3] in spans) == (t == 2*u), "B overlap")
        check(not decisive or FACETS[4] in spans, "A ordering")
        check(t != 2*u or FACETS[1] in spans, "AB ordering")
        check(errors(old, pairs) == ([[148,65]] if decisive else []), "only possible signed error")
    all_edges = set().union(*distinct)
    check((rejected, len(distinct), len(all_edges)) == (29,63,143), "task census")
    check(equal == {frozenset(comparisons(v)) for v in TASKS}, "equal nuisances")
    print("All 113 equality patterns, 29 ambiguous, 63 solvable comparison sets, 143 edges")


def verify_search(pairs, before, after, trace):
    """Check every rejected mask, weight correction and terminal scan."""
    check(len(trace) == ORDER.index(after["mask"])+1, "mask count")
    counters = [len(trace), 0, 0]
    for mask, (candidate, kind, history) in zip(ORDER[:len(trace)], trace, strict=True):
        check(mask == candidate, "priority")
        if kind == "cycle":
            arcs = {(x & mask, y & mask) for x, y in pairs}
            check(len(history) >= 2 and history[0] == history[-1] and
                  all(arc in arcs for arc in zip(history, history[1:])), "incorrect cycle")
            check(mask != after["mask"], "cyclic winner")
            continue
        check(ranks(mask, pairs) is not None, "missed cycle")
        steps = {difference(x,y,mask): (x,y) for x,y in sorted(pairs, reverse=True)}
        w = [a if mask & (1 << j) else 0 for j,a in enumerate(before["weights"])]
        for iteration in range(len(history)+1):
            gap, d = min((sum(v*a for v,a in zip(w,t,strict=True)),t) for t in steps)
            counters[2] += len(steps)
            if iteration == len(history):
                break
            w = [v+a for v,a in zip(w,d,strict=True)]
            check(gap <= 0 and history[iteration] == [gap, *steps[d], w], "incorrect mistake")
            counters[1] += 1
        if mask == after["mask"]:
            check(kind == "accepted" and gap > 0 and len(history) <= 256, "bad termination")
            check(after == dict(mask=mask, weights=w, subsets=FEATURES), "weight mismatch")
        else:
            check(kind == "capped" and gap <= 0 and len(history) == 256, "unexplained rejection")
    return counters


def closure(log):
    states = log["states"]
    check([(p["mask"], p["weights"]) for p in states] == [
        (0,[0]*8), (128,[0]*7+[1]), (68,[0,0,-1,0,0,0,-1,0]),
        (7,[-1,1,-1]+[0]*5), (7,[-2,1,-1]+[0]*5)], "teacher states")
    E = [observation_check(v, t) for v, t in zip(TASKS, log["tasks"], strict=True)]
    check(len(log["cold"]) == len(log["replay"]) == 32, "all prior sets")
    for subset, ((index, trace), replay) in enumerate(zip(log["cold"], log["replay"], strict=True)):
        which = [j for j in range(5) if subset & (1 << j)]
        check(index == max((LEVEL[j] for j in which), default=0), "wrong class")
        prior = set().union(*(E[j] for j in which))
        if prior:
            verify_search(prior, states[0], states[index], trace)
        else:
            check(trace == [], "nonempty initial history")
        for j, (next_state, h) in enumerate(replay):
            check(next_state == max(index, LEVEL[j]), "replay is not a maximum")
            verify_search(prior | E[j], states[index], states[next_state], h)
        check(len(replay) == 5, "all replay transitions")
    longest = [(0,0,0) for _ in states]
    costs = ((1,2,2,3,5), (0,2,2,3,5), (0,0,0,2,5), (0,0,0,0,2), (0,0,0,0,0))
    for i, (state, guards, local) in enumerate(zip(states,log["guarded"],log["local"],strict=True)):
        for j, (pairs, (b, trace), (a, full)) in enumerate(zip(E,guards,local,strict=True)):
            masks, updates, _ = verify_search(pairs, state, states[a], full)
            skip = not errors(state["weights"], pairs)
            check(skip == (i >= LEVEL[j]) and b == max(i, LEVEL[j]), "wrong retention")
            if skip:
                check(trace == [], "unneeded search")
            else:
                check(b == a and full == trace, "extra replay")
                # Count every update, even those on a rejected representation.
                check(all(kind != "capped" for _,kind,_ in trace), "unexpected capped mask")
                check(updates == costs[i][j] and masks == (0,9,27,38,38)[b], "transition cost")
                step = (1, masks, updates)
                longest[b] = tuple(max(v+g,t) for v,g,t in zip(longest[i],step,longest[b],strict=True))
    check(longest[-1] == (4,112,8), ("worst prefix", longest))
    print("Verified all 160 replay transitions, 25 guarded and 25 unconditional. Maxima", longest[-1])
    return E


def students(log):
    base = archive()
    early = [t for block in base["blocks"][:2] for t in block if "edges" in t]
    heads = [frozenset(comparisons(v)) for v in TASKS]
    family = [heads.index(comparisons(t["values"])) for t in early]
    check(sorted(family) == [0,1,1,2,4], "original five tasks")
    check([t["values"] for t in early if errors([-1,1,-2]+[0]*5, comparisons(t["values"]))]
          == [[3,1,1]], "counterexample for through-two teacher")
    last = set().union(*(comparisons(t["values"]) for t in base["blocks"][-1]))
    allpairs = universe()
    check({b & 31 for a,b in last} - {a & 31 for a,b in last} == {1,20}, "sinks")
    check(all(ranks(m,last) is None for m in ORDER[:163]) and ORDER[163] == 31, "student mask")
    for level, (teacher, run) in enumerate(zip(log["states"], log["students"], strict=True)):
        w = teacher["weights"]
        d = w[2]+w[4]-w[0]
        hint = [20,1] if d > 0 else [1,20] if d < 0 else []
        check(run["teacher"] == teacher and run["hint"] == hint and run["sinks"] == [1,20], "advice")
        pairs = last | ({tuple(hint)} if hint else set())
        bad = errors(run["model"]["weights"], allpairs)
        check_fit(dict(run, failures=bad), pairs, [0]*8, allpairs)
        check(len(bad) == (0 if level == 4 else 4), "student effect")
    check(log["students"][4]["model"] == base["policies"]["final"], "student identity")
    counts = Counter()
    for ids in range(1,32):
        subset = {family[k] for k in range(5) if ids & (1 << k)}
        teacher = log["cold"][sum(1 << j for j in subset)][0]
        hint = log["students"][teacher]["hint"]
        check((hint == [20,1]) == (4 in subset), "teacher deletion")
        counts[tuple(hint)] += 1
    check(counts == Counter({(20,1):16, (1,20):14, ():1}), "advice frequencies")
    print("Nonempty subsets with correct, reversed and absent advice", 16, 14, 1)
    # Replay with the same guard isolates the effect of skipping satisfied fits.
    costs = {}
    for mode, expected in (("local", (24,15360,1080)), ("replay", (120,19728,804)),
                           ("guarded", (120,7206,804)), ("guarded_replay", (120,7206,804))):
        success = masks = updates = 0
        for order in permutations(range(5)):
            subset = state = 0
            for j in order:
                event = family[j]
                if mode in ("replay", "guarded_replay"):
                    nxt, trace = log["replay"][subset][event]
                    if mode == "guarded_replay" and not errors(log["states"][state]["weights"], heads[event]):
                        check(nxt == state, "invalid replay skip")
                        trace = []
                else:
                    nxt, trace = log[mode][state][event]
                masks += len(trace)
                updates += sum(len(data) for _, kind, data in trace if kind != "cycle")
                subset |= 1 << event
                state = nxt
            check((state == 4) == (mode != "local" or family[order[-1]] == 4), "order effect")
            success += int(state == 4)
        costs[mode] = success, masks, updates
        check(costs[mode] == expected, "teacher resource totals")
        print(mode, success, "successes,", masks, "mask trials,", updates, "updates")
    return costs


def boundary(log):
    decisive = comparisons((3,1,1))
    initial = log["states"][0]
    for (entry, old, trace, (full, replay), (new, kept)), v, final in zip(
            log["ambiguity"], [(1,2,2), (1,2,4)], [7,35], strict=True):
        pairs = observation_check(v, entry)
        verify_search(pairs, initial, old, trace)
        verify_search(pairs | decisive, old, full, replay)
        verify_search(decisive, old, new, kept)
        check(old == log["states"][1] and new == log["states"][4] and full["mask"] == final,
              "indistinguishable teacher states")
        check(errors(new["weights"], pairs) == ([] if final == 7 else [[168,16]]), "forgetting")
    print("Same weights, same next task, different replay masks 7 and 35")
    core = [(3,1,1), (2,1,4), (2,4,1)]
    active = []
    work = []
    for (records, model, trace), tasks, expected in zip(log["short"], (core, core+[(4,2,1)]),
                                                        ([164,825,15096], [164,57,1218]), strict=True):
        pairs = set().union(*(observation_check(v, t) for v,t in zip(tasks, records, strict=True)))
        stats = verify_search(pairs, initial, model, trace)
        check(stats == expected and pack(model) == Path("model/routed.json").read_bytes(), "course cost")
        work.append((len(tasks), len(tasks)*216, len(pairs), *stats))
        active.append({difference(x,y,31) for x,y in pairs})
        if len(tasks) == 3:
            witnesses = {170: [(8,176), (32,140), (192,1), (192,1)],
                         172: [(10,1), (34,192), (130,104)],
                         184: [(10,4), (34,192), (130,104)]}
            check([m for m,k,_ in trace if k == "capped"] == sorted(witnesses), "stalled hypotheses")
            for mask, sequence in witnesses.items():
                check(set(sequence) <= pairs, "sum uses unobserved constraint")
                check(all(sum(axis) == 0 for axis in zip(*(difference(a,b,mask) for a,b in sequence))),
                      "no zero-sum certificate")
        else:
            check(all(k == "cycle" for m,k,_ in trace[:-1]), "missed cycle")
        print(len(tasks), "tasks,", len(pairs), "pairs, masks / updates / margins", stats)
    check(active[0] == active[1] and len(active[0]) == 21, "different accepted constraints")
    return witnesses, work


if __name__ == "__main__":
    stream = load()
    classes()
    closure(stream)
    students(stream)
    boundary(stream)
