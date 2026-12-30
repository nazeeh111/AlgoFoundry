"""Follow-up analysis on the exposed 42 tasks. Never used to score the trial.

Use the independent verification implementation for action order, case
selection, training-case retrieval and the original controllers. Run
tools/check-seven-paper.sh to authenticate those inputs and the full paths.
"""
from collections import defaultdict
from fractions import Fraction
from functools import lru_cache, reduce
from itertools import combinations, product
from operator import or_
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verification.quiet_game import (
    DELTA, PRIVATE, UNIVERSE, accepts, check, load, read, solutions,
)
from verification.quiet_orders import (
    DATA, EXPECTED, ORIGINAL, course, orders, primaries, priority,
)
from verification.quiet_panel import ALL, NAMES, passing, satisfying
from verification.quiet_prior import ACTIONS, lessons, positive

OUTPUT = Path("results/routed/seven-analysis.json")
# Program identifiers use the trial's order. Proof masks use PRIVATE's order.
ID = {w: i for i, w in enumerate(ACTIONS)}
BIT = {ID[w]: 1 << i for i, w in enumerate(PRIVATE)}
FIXED = (2704, 13556, 8432, 5175)
# These three certificates use the primary labels in hindsight.
DIRECT = {248: 11312, 352: 11312, 356: 13552, 376: 11480, 568: 11312, 576: 5170}
FILTER = (11317, 5170, 5172, 11480, 11352, 13552)
LOCKED = {292: 11317, 316: 13552, 376: 13556, 388: 13552,
          403: 2735, 475: 2735, 576: 84}


def cohort():
    tasks = {i: frozenset(row["feedback"]) for i, row, keep in primaries() if keep}
    check(len(tasks) == len(set(tasks.values())) == 42, "primary cases")
    check(all(solutions(ds) for ds in tasks.values()), "infeasible primary")
    return tasks


def two_trials(tasks):
    """Lower bounds for *every* verifier order, including feedback-blind search."""
    train = {ds for block in lessons(course()[1]) for _, ds in block}
    archive = [(frozenset(ds), satisfying(ds)) for ds in train]
    ranks = orders()
    informed = sum(1 << j for j in BIT)
    out = {}
    for name in NAMES:
        live = informed if name == "informed" else ALL
        first = priority(name, live, set(), ranks, archive)
        responses = {}
        costs = []
        for ds in tasks.values():
            failures = [d for d in ds if not positive(ACTIONS[first], DELTA[d])]
            best = 3 if failures else 1
            for d in failures:
                if d not in responses:
                    left = live & passing(DELTA[d])
                    errors = {DELTA[d]}
                    if name == "blind":
                        left, errors = live ^ (1 << first), set()
                    responses[d] = priority(name, left, errors, ranks, archive)
                if all(positive(ACTIONS[responses[d]], DELTA[e]) for e in ds):
                    best = 2
            costs.append(best)
        out[name] = sum(costs)
    return out


def variation(records, floors):
    """Exact common-order comparison. Only the two leaders can win."""
    totals = records["totals"]
    for tag in NAMES:
        if tag in ORIGINAL:
            check(floors[tag] <= totals[tag][3], "invalid two-trial lower bound")
        else:
            check(floors[tag] > 64, "another contender")
    check(totals["after4"][3:5] == [64, 64] and totals["after3"][3] > 64
          and totals["last"][3] > 64, "checkpoint ranges")
    laws = {}
    for tag in ("frequency", "memory"):
        varying, constant = [], 0
        for row in records["primary"]:
            law = defaultdict(Fraction)
            for path, p, q in row[tag]:
                law[len(path)] += Fraction(p, q)
            check(sum(law.values()) == 1, "path probabilities")
            if len(law) > 1:
                varying.append((row["id"], law))
            else:
                constant += next(iter(law))
        check(len(varying) == 1, "expected one variable case")
        subject, law = varying[0]
        laws[tag] = (subject, {c + constant: p for c, p in law.items()})
    (i, a), (j, b) = laws.values()
    check(i != j and max(a) < 64 and max(b) <= 64, "dependent or overlapping leaders")
    result = {label: Fraction() for label in ("frequency", "tie", "memory")}
    for x, y in product(a, b):
        result["frequency" if x < y else "memory" if y < x else "tie"] += a[x] * b[y]
    return dict(subjects=[i, j],
                totals={k: {str(c): str(p) for c, p in law.items()} for k, (_, law) in laws.items()},
                winner={k: str(p) for k, p in result.items()})


def coverage(tasks):
    valid = {i: solutions(ds) for i, ds in tasks.items()}
    hits = {j: frozenset(i for i, v in valid.items() if v & bit) for j, bit in BIT.items()}
    distinct = set(hits.values())
    maximal = [s for s in distinct if not any(s < t for t in distinct)]
    best = [max(len(frozenset.union(*c)) for c in combinations(maximal, r)) for r in range(1, 5)]
    actual = [len(frozenset.union(*(hits[j] for j in FIXED[:r]))) for r in range(1, 5)]
    check(best == actual == [31, 39, 41, 42], "fixed optimum")
    starts = sorted(j for j, h in hits.items() if len(h) == best[0])
    check(starts == [2704, 11317], "first proposals")
    check(max(len(hits[11317] | s) for s in distinct) == 38, "prefix tradeoff")
    # One reply forces a common second proposal on two incompatible tasks.
    for first, d, i, j in [(2704, 367, 8, 65), (8444, 316, 65, 77)]:
        check(d in tasks[i] & tasks[j] and not BIT[first] & accepts(d)
              and not valid[i] & valid[j], "missing conflict")
    return dict(distinct=len(distinct), maximal=len(maximal), best=best,
                fixed=list(FIXED), starts=starts, fixed_cost=4 * len(tasks) - sum(best[:3]))


def compression(tasks):
    """A direct response table needs four distinct second actions.

    A single ranking with rejection filtering needs at least five. In either
    case the count excludes the common first program.
    """
    start = 11317
    groups = defaultdict(set)
    for i, ds in tasks.items():
        for d in ds:
            if not BIT[start] & accepts(d):
                groups[d].add(i)
    check(set(groups) == set(DIRECT), "first reply classes")
    choices = {d: solutions(set().union(*(tasks[i] for i in group)))
               for d, group in groups.items()}
    check(all(choices[d] & BIT[j] for d, j in DIRECT.items()), "wrong direct answer")
    separated = (248, 356, 376, 576)
    check(all(not choices[d] & choices[e] for d, e in combinations(separated, 2)),
          "not four disjoint classes")
    check(len(set(DIRECT.values())) == 4, "table width")
    # To use only four second actions, 352 has to share with one of the four.
    shared = choices[352] & reduce(or_, (choices[d] for d in separated))
    check(shared == BIT[2704] | BIT[11312] and choices[356] == BIT[13552],
          "possible shared responses")
    # On either reply both prospective answers survive the same filter.
    check(not shared & ~accepts(356) and choices[356] & accepts(352),
          "priority obstruction")
    return {str(d): dict(cases=sorted(groups[d]), count=choices[d].bit_count(),
                         action=DIRECT[d]) for d in sorted(groups)}


def safe_moves(upper):
    """Recompute safe action sets from the verified 75 envelopes.

    The recursive state is a set of envelopes. Require every inequality
    whose possible child has no remaining winning move. At budget one,
    require the entire union. This verifier uses a different program order
    from the compiler and never loads a learned ranking.
    """
    masks = {d: int(s, 16) for d, s in upper["replies"]}
    replies = sorted(((s, accepts(d)) for d, s in masks.items()),
                     key=lambda pair: (-pair[0].bit_count(), pair[1].bit_count()))

    @lru_cache(None)
    def options(state, budget):
        if not state:
            return UNIVERSE
        if not budget:
            return 0
        viable = UNIVERSE
        for support, yes in replies:
            child = state & support
            if child and viable & ~yes and (budget == 1 or not options(child, budget - 1)):
                viable &= yes
                if not viable:
                    break
        return viable

    return (1 << len(upper["menu"])) - 1, masks, options


def replay(tasks, first, next_action, safe):
    """Check every possible rejection, recording shared prefixes only once.

    A prefix that leaves the panel may switch to an arbitrary safe policy.
    The proof that each chosen move is safe includes *all* off-panel replies.
    """
    root, masks, options = safe
    decisions = {}
    costs = {}

    def visit(ds, path, state):
        if path not in decisions:
            j = next_action(path) if path else first
            check(j in BIT and BIT[j] & options(state, 7 - len(path)), "unsafe continuation")
            check(all(BIT[j] & accepts(d) for d in path), "ignored previous error")
            decisions[path] = j
        j = decisions[path]
        bad = [d for d in ds if not BIT[j] & accepts(d)]
        if not bad:
            return {1 + len(path)}
        counts = set()
        for d in bad:
            child = state & masks.get(d, 0)
            check(child and len(path) < 6, "unexpected terminal")
            counts |= visit(ds, path + (d,), child)
        return counts

    for i, ds in tasks.items():
        lengths = visit(ds, (), root)
        costs[i] = max(lengths)
    return dict(worst_total=sum(costs.values()), first=list(costs.values()).count(1),
                third=sorted(i for i, c in costs.items() if c >= 3),
                maximum=max(costs.values()),
                prefixes=[[list(p), j] for p, j in sorted(decisions.items())])


def filtered(order):
    def choose(path):
        consistent = solutions(path)
        return next(j for j in order if BIT[j] & consistent)
    return choose


def analyse():
    tasks = cohort()
    floors = two_trials(tasks)
    laws = variation(load(DATA, EXPECTED), floors)
    fixed = coverage(tasks)
    answers = compression(tasks)
    safe = safe_moves(read()[0])
    check(safe[2](safe[0], 7).bit_count() == 44, "root width")
    direct = replay(tasks, 11317, lambda p: DIRECT[p[0]], safe)
    ranked = replay(tasks, FILTER[0], filtered(FILTER), safe)
    locked = replay(tasks, 8444, lambda p: LOCKED[p[0]] if len(p) == 1 else 8432, safe)
    # Passing every task still present in the observed cohort need not
    # protect the remaining budget on the larger class of instruments.
    state = safe[1][316] & safe[1][292]
    check(solutions(tasks[65]) & BIT[11317] and not safe[2](state, 5) & BIT[11317],
          "lost example of a move outside the sufficient safe set")
    for row in (direct, ranked):
        check((row["first"], row["maximum"], row["worst_total"]) == (31, 2, 53),
              "adaptive optimum")
    check((locked["first"], locked["maximum"], locked["third"], locked["worst_total"])
          == (27, 3, [65], 58), "locked optimum")
    safe[2].cache_clear()
    return dict(two_trial_floors=floors, independent_uniform_orders=laws, coverage=fixed,
                classes=answers, table=direct, ranking=ranked, locked=locked)


if __name__ == "__main__":
    result = analyse()
    if sys.argv[1:] == ["--json"]:
        print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    else:
        check(sys.argv[1:] == [], "unexpected arguments")
        check(json.loads(OUTPUT.read_bytes()) == result, "supplement mismatch")
        print("All-order bounds", result["two_trial_floors"])
        print("Winning probabilities", result["independent_uniform_orders"]["winner"])
        print("Hindsight costs, fixed / adaptive / locked first",
              result["coverage"]["fixed_cost"], result["table"]["worst_total"],
              result["locked"]["worst_total"])
