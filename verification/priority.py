"""Order-by-order comparison using an independent integral over reply priorities.

No search controller, harness or order-expansion code is imported. Verify
the submitted programs and the measures of *all* terminal transcripts.
The joint law uses the same order for both programs on each instrument.
"""
from fractions import Fraction
from functools import lru_cache
from itertools import permutations
from pathlib import Path
import json
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verification.field_moves import ControllerAudit, NAMES, OLD, IDS, BIT, data
from verification.quiet_game import DELTA, check, solutions
from verification.quiet_panel import orders, priority, trace, ALL, passing, positive, satisfying, witnesses
from verification.quiet_prior import ACTIONS, lessons
from verification.routed_quiet import pack, read

TRIAL = Path("results/field")
ROOT = Path("results/routed")
EXPANDED = [k for k in NAMES if k not in OLD or k in ("after4", "last", "frequency", "memory")]
EXTRA = [i for i in range(1, 15) if i != 8]


def exposure():
    tasks = {ds for part in lessons(read()[1]) for _, ds in part}
    return orders(), [(frozenset(ds), satisfying(ds)) for ds in tasks]


def floor(tag, ds, resources):
    """Lower bound loss by assuming guaranteed success on the third proposal."""
    ranks, archive = resources
    live = ALL
    if tag == "informed":
        live = satisfying(witnesses(dict(key=("prior", 4, 0), groups=[]))[1])
    j = priority(tag, live, set(), ranks, archive)
    rejected = [d for d in ds if not positive(ACTIONS[j], d)]
    if not rejected:
        return 1
    for d in rejected:
        survivors = live & passing(d) if tag != "blind" else live ^ (1 << j)
        k = priority(tag, survivors, {d}, ranks, archive)
        if all(positive(ACTIONS[k], x) for x in ds):
            return 2
    return 3


def below(rows, primary, resources):
    estimates = {}
    cases = [[DELTA[d] for d in rows[i]["ordered"]] for i in primary]
    for tag in OLD:
        if tag not in EXPANDED:
            estimates[tag] = sum(floor(tag, ds, resources) for ds in cases)
    return estimates


def course(mask):
    if mask in (0, 8, 15):
        return {0: "plain", 8: "latest", 15: "clean_pool"}[mask]
    return "subset"+str(mask)


def with_subsets():
    auditor = ControllerAudit()
    hit = [[solutions(ds) for _, ds in section] for section in data()[1:]]
    for m in EXTRA:
        masks = [x for k, section in enumerate(hit) if 2**k & m for x in section]
        auditor.ranks[course(m)] = sorted(IDS, key=lambda j:
                                         sum(not x & BIT[j] for x in masks))
    return auditor


@lru_cache(maxsize=32768)
def integral(edges):
    """Integrate i.i.d. continuous priorities by adding required minima last first.

    Each edge (a,b) requires a earlier than b. For fixed priorities of
    left endpoints, every other constrained variable contributes a factor
    1 minus its latest predecessor's time. Integrate in decreasing order
    of time over left endpoints. A cycle contributes zero.
    """
    if not edges:
        return Fraction(1)
    left = sorted({x for x, _ in edges})
    index = {x: 1 << i for i, x in enumerate(left)}
    after = [sum(index[y] for a, y in edges if a == x and y in index) for x in left]
    outside = {y for _, y in edges if y not in index}
    before = [sum(index[x] for x, b in edges if y == b) for y in outside]

    @lru_cache(None)
    def integrate(tail):
        if tail.bit_count() == len(left):
            return Fraction(1)
        value = Fraction()
        for i, future in enumerate(after):
            if tail >> i & 1 or future & ~tail:
                continue
            picked = tail | (1 << i)
            denominator = picked.bit_count() + sum(bool(v & picked) for v in before)
            value += integrate(picked)/denominator
        return value

    result = integrate(0)
    integrate.cache_clear()
    return result


def verify_paths(tag, book, paths, auditor, resources):
    seen, menu = set(), []
    truth = book["ordered"]
    for path, a, b in paths:
        key = tuple((j, d) for j, d in path)
        check(key and key not in seen and all(type(j) is int and 0 <= j < len(ACTIONS)
              and (d is None or type(d) is int and d in truth) for j, d in key), "bad transcript")
        seen.add(key)
        edges = set()
        for j, d in key:
            rejected = {v for v in truth if not positive(ACTIONS[j], DELTA[v])}
            if rejected:
                check(d in rejected, "false rejection")
                edges.update((d, r) for r in rejected-{d})
            else:
                check(d is None, "false failure")
        graph = frozenset(edges)
        p = integral(graph)
        check(p > 0 and p == Fraction(a, b), "incorrect individual probability")
        status = "solved" if path[-1][1] is None else "limit"
        if tag in OLD:
            head = list(dict.fromkeys(d for _, d in key if d is not None))
            order = head+sorted(set(truth)-set(head))
            trace(tag, [status, path], order, *resources)
        else:
            auditor.check_run(tag, path, status)
        menu.append((len(path) if status == "solved" else 9, graph, key, p))
    # Verified deterministic transcripts are disjoint events, since the
    # first different reply cannot be first in two ways. Unit mass gives
    # coverage even for orders that would be extremely unlikely to sample.
    check(sum(v[3] for v in menu) == 1, "missing transcript")
    if tag in NAMES:
        for run in book["rounds"]:
            observed = tuple(map(tuple, run["runs"][NAMES.index(tag)][1]))
            check(observed in seen, "published path absent")
    return menu


def differences(a, b, cases):
    """Independently combine the exact law of the total difference."""
    distribution = {0: Fraction(1)}
    changed = variable = 0
    for i in cases:
        local = {}
        same = True
        for v, x, t, _ in a[i]:
            for w, y, u, _ in b[i]:
                p = integral(x | y)
                if p:
                    same &= t == u
                    local[w-v] = local.get(w-v, 0)+p
        check(sum(local.values()) == 1, "joint measure")
        variable += len(local) > 1
        changed += not same
        combined = {}
        for offset, p in distribution.items():
            for delta, q in local.items():
                combined[delta+offset] = combined.get(delta+offset, 0) + p*q
        distribution = combined
    lo = min(distribution)
    return [lo, max(distribution), str(sum(x*p for x, p in distribution.items())),
            str(distribution[lo]), changed, variable]


def verify():
    records = json.loads(zlib.decompress((ROOT/"priority-paths.zlib").read_bytes()))
    report = json.loads((ROOT/"priority.json").read_bytes())
    _, *books = json.loads(zlib.decompress((TRIAL/"observations.zlib").read_bytes()))
    groups = json.loads((TRIAL/"totals.json").read_bytes())
    audit, resources = with_subsets(), exposure()
    methods = [*EXPANDED, *map(course, EXTRA)]
    traces = {k: {} for k in methods}
    for i, row in zip(groups["primary"], records, strict=True):
        check(set(row) == set(methods) | {"id"} and row["id"] == i, "subject roster")
        for k in methods:
            traces[k][i] = verify_paths(k, books[i], row[k], audit, resources)

    for label in ("primary", "strict"):
        cases = groups[label]
        result = report[label]
        check(set(result["costs"]) == set(methods), "wrong methods")
        for k in methods:
            p = [traces[k][i] for i in cases]
            counts = [len(x) for x in p]
            prices = [[t[0] for t in choices] for choices in p]
            expected = [sum(counts), sum(map(min, prices)), sum(map(max, prices)),
                        str(sum(t[0]*t[3] for choices in p for t in choices))]
            check(result["costs"][k] == expected, ("marginal", k))
        delta = result["differences"]
        for ref in ("clean_pool", "subset11"):
            check(all(ref+"/"+m in delta for m in methods if m != ref), "missing comparison")
        for pair, expected in delta.items():
            a, b = pair.split("/")
            check(differences(traces[a], traces[b], cases) == expected, ("paired", a, b))
        chains = []
        for order in permutations(range(4)):
            mask = 0
            gains = []
            for j in order:
                old = course(mask)
                mask += 2**j
                gains.append(delta[course(mask)+"/"+old][0])
            if all(v > 0 for v in gains):
                chains.append([[2**j for j in order], gains])
        check(result["strict_chains"] == chains, "training histories")
        triples = []
        for order in permutations((1, 2, 4, 8), 3):
            path = [course(sum(order[:i])) for i in range(4)]
            gains = [delta[b+"/"+a][0] for a, b in zip(path, path[1:])]
            if min(gains) > 0:
                triples.append((order, gains))
        bound = min(delta["subset11/"+k][0] for k in EXPANDED)
        check(bound == (4 if label == "primary" else 1), "retrospective advantage")
        print(label, "always improving histories", chains, triples)
        print(label, "minimum omission advantage", bound)

    censored = {k: sum(v[0] == 9 for outcomes in traces[k].values() for v in outcomes)
                for k in methods}
    censored = {k: n for k, n in censored.items() if n}
    check(censored == {"last": 56, "memory": 208}, "changed nonacceptance counts")
    print("Censored paths", censored)
    for label, leader in (("primary", "clean_pool"), ("strict", "subset11")):
        for k in sorted(censored):
            # Even giving a timeout the price of its eight actual payments
            # cannot make either of these controls tie the indicated leader.
            paid = {i: [(min(c, 8), v, t, p) for c, v, t, p in tape]
                    for i, tape in traces[k].items()}
            gap = differences(traces[leader], paid, groups[label])[0]
            check(gap > 0, "paid-call comparison failed")
            print("Paid-call floor relative to", leader, label, k, gap)

    main = report["primary"]
    bounds = below(books, groups["primary"], resources)
    check(len(bounds)+len(EXPANDED) == len(NAMES) == 34, "coverage")
    check(min(bounds.values()) > main["costs"]["clean_pool"][2], "untested contender")
    ties = sorted(k for k in EXPANDED if k != "clean_pool" and
                  main["differences"]["clean_pool/"+k][0] == 0)
    check(all(main["differences"]["clean_pool/"+k][0] >= 0
              for k in EXPANDED if k != "clean_pool"), "another policy can win")
    strict = below(books, groups["strict"], resources)
    check(min(strict.values()) > report["strict"]["costs"]["subset11"][2],
          "untested strict comparison")
    check(ties == ["latest", "pooled"] and
          main["differences"]["clean_pool/latest"][3] == "25/1492992", "tie probability")
    print("Two-proposal floors", bounds, strict)
    print("Possible ties with the symbolic pool", ties)
    print("Checked", sum(v[0] for v in main["costs"].values()), "single-policy paths")


if __name__ == "__main__":
    verify()
