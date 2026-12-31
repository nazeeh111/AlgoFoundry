"""Each solver sees a verifier. No case identifiers are passed to a solver."""
from hashlib import sha256
from time import process_time_ns

from algofoundry.quiet_balance import IDS, FULL, problem
from algofoundry.quiet_field import Planner, Policy, STAGES, load
from algofoundry.quiet_game import load as game
from algofoundry.quiet_guard import load as guard, CODES
from algofoundry.quiet_rank import PROGRAMS, agrees, dot, valid, first
from algofoundry.routed import require
from bench.field_fit import CODE, curriculum
from bench.quiet_agents import POLICIES, prepare, run, storage
from bench.quiet_game import passes
from bench.routed_train import pack

COMPILED = ("depth_trained", "depth_frequency")
GREEDY = ("uniform", "late", "learned", "guard_uniform", "guard_late")
EXTRA = ("unplanned", "archive", "clean_pool", "fixed_open")
NAMES = (*POLICIES, *COMPILED, *GREEDY, *STAGES, *EXTRA)
INDEX = {w: i for i, w in enumerate(PROGRAMS)}
BUDGET = 8


def warm(policy):
    """Precompute grammar states and unweighted shortest-depth masks."""
    states = {}
    rows = problem().replies

    def visit(s):
        if s in states:
            return states[s][0]
        k, v = policy.planner.shortest(s)
        j = next(i for i in policy.order if v >> i & 1)
        states[s] = (k, IDS[j])
        for m, ok, _ in rows:
            if s & m and not ok >> j & 1:
                require(visit(s & m) < k, "not strictly descending")
        return k

    require(visit(problem().initial) == 7, "changed worst case")
    return [len(states), sha256(pack(sorted(states.items()))).hexdigest()]


def resources():
    start = process_time_ns()
    for d in CODES:
        agrees(d)
        passes(d)
    old = prepare()
    controllers = {"depth_"+key: game(key) for key in ("trained", "frequency")}
    a, b = guard(), guard("late")
    controllers.update(uniform=a.reference, late=b.reference, learned=a.learned,
                       guard_uniform=a, guard_late=b)
    prior = process_time_ns()
    planner, weights = Planner(), load()
    orders = {tag: weights.rank(tag) for tag in STAGES}
    orders["clean_pool"] = sorted(range(len(IDS)),
                                  key=lambda i: -sum(q[i] for q in weights.counts[1:]))
    first_rule = next(i for i in orders["field"] if planner.shortest(problem().initial)[1] >> i & 1)
    representatives = {}
    for tag, order in orders.items():
        controllers[tag] = Policy(tuple(order), planner)
        representatives[tag] = warm(controllers[tag])
    complete = process_time_ns()
    archive = []
    for block in curriculum():
        for _, ds in block:
            support = FULL
            for r in ds:
                support &= passes(CODES[r])
            if support:
                archive.append((frozenset(ds), support))
    hist = dict(reachable=representatives, mask_subproblems=planner.allowed.cache_info().currsize,
                states=planner.shortest.cache_info().currsize,
                source_counts=[len(archive), sum(len(ds) for ds, _ in archive)],
                private_width=len(IDS), ordinary=storage(old), first_rule=IDS[first_rule])
    durations = [prior-start, complete-prior, process_time_ns()-complete]
    return (old, controllers, orders["field"], archive, first_rule), hist, durations


def extended(tag, ask, state):
    """Separate search, memory and the first recommendation."""
    _, controllers, order, sources, opening = state
    planner = controllers["field"].planner
    errors = set()
    envelopes, live, trace = problem().initial, FULL, []
    for turn in range(BUDGET):
        if tag == "unplanned":
            j = next(i for i in order if live >> i & 1)
        else:
            _, options = planner.shortest(envelopes)
            if tag == "fixed_open":
                j = first(options) if turn else opening
            else:
                require(tag == "archive", "no such control")
                votes = []
                for ds, successful in sources:
                    overlap = len(errors & ds)
                    if overlap and successful & options:
                        votes.append((-overlap, successful.bit_count(), first(successful & options)))
                j = min(votes)[-1] if votes else next(i for i in order if options >> i & 1)
        reply = ask(PROGRAMS[IDS[j]])
        trace.append((IDS[j], reply))
        if reply is None:
            return trace, "solved"
        live &= passes(reply)
        errors.add(CODE[reply])
        envelopes &= problem().support.get(reply, 0)
        if (not live if tag == "unplanned" else not envelopes):
            return trace, "refuted"
    return trace, "limit"


def execute(tag, verify, state):
    old, controllers = state[:2]
    if tag in POLICIES:
        return run(tag, verify, old)
    if tag in controllers:
        answer = controllers[tag].search(verify)
        return [(INDEX[w], d) for w, d in answer.history], "solved" if answer.solved else "refuted"
    return extended(tag, verify, state)


def trial(ordered, state, offset):
    """Use one fixed verifier order for all solvers on this instance."""
    truth = valid(ordered)
    results, times = {}, {}
    start = offset % len(NAMES)
    for tag in (*NAMES[start:], *NAMES[:start]):
        calls = []

        def verify(w):
            require(len(calls) < BUDGET, "submission limit")
            failures = [d for d in ordered if dot(w, d) <= 0]
            d = failures[0] if failures else None
            calls.append((INDEX[w], d))
            return d

        clock = process_time_ns()
        p, status = execute(tag, verify, state)
        times[tag] = process_time_ns()-clock
        require(p == calls and 0 < len(p) <= BUDGET and
                ((status == "solved" and p[-1][1] is None and truth >> p[-1][0] & 1)
                 or (status == "refuted" and not truth)
                 or (status == "limit" and len(p) == BUDGET)), "incorrect search record")
        if tag not in (*POLICIES, "uniform", "late", "unplanned"):
            require(len(p) <= 7 and status != "limit", "seven-call policy failed")
        results[tag] = [status, [[j, None if d is None else CODE[d]] for j, d in p]]
    return dict(runs=[results[k] for k in NAMES], ns=[times[k] for k in NAMES])
