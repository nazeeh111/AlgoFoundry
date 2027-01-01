"""Post-trial expansion of all supported paths of the competitive policies.

The earlier trial, agent implementations, measurements and ordering remain
immutable. The additional subset policies are retrospective interventions.
"""
from fractions import Fraction
from itertools import permutations
from pathlib import Path
import json
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.quiet_field import Policy, load
from algofoundry.quiet_rank import dot, PROGRAMS
from algofoundry.routed import require
from bench.field_run import load_record
from bench.field_solvers import CODES, IDS, INDEX, NAMES, POLICIES, execute, resources
from bench.quiet_orders import probability, Fork
from bench.routed_train import pack

CERT = Path("results/routed/priority-paths.zlib")
TABLE = Path("results/routed/priority.json")
HISTORICAL = ("after4", "last", "frequency", "memory")
PRIMARY = Path("results/field/totals.json")


def name(mask):
    return {0: "plain", 8: "latest", 15: "clean_pool"}.get(mask, f"subset{mask}")


def additions(state):
    controllers = state[1]
    model = load()
    for mask in range(1, 15):
        if mask == 8:
            continue
        groups = [block for j, block in enumerate(model.counts[1:]) if mask >> j & 1]
        count = [sum(v) for v in zip(*groups, strict=True)]
        ranking = tuple(sorted(range(len(IDS)), key=lambda j: -count[j]))
        controllers[name(mask)] = Policy(ranking, controllers["field"].planner)
    return [n for n in NAMES if n in HISTORICAL or n not in POLICIES] + [
        name(i) for i in range(1, 15) if i != 8]


def options(method, state, hidden):
    """Branch on verifier replies only. A path leaf includes its terminal call."""
    leaves = []
    failed = {}

    def visit(prefix):
        steps = []
        conditions = []

        def ask(w):
            j = INDEX[w]
            if j not in failed:
                failed[j] = frozenset(d for d in hidden if dot(w, CODES[d]) <= 0)
            choices = failed[j]
            r = None
            if choices:
                if len(steps) == len(prefix):
                    raise Fork(choices)
                r = prefix[len(steps)]
                require(r in choices, "inconsistent path")
                conditions.append((r, choices))
            steps.append([j, r])
            return None if r is None else CODES[r]

        try:
            _, status = execute(method, ask, state)
        except Fork as q:
            for r in sorted(q.args[0]):
                if probability((*conditions, (r, q.args[0]))):
                    visit((*prefix, r))
            return
        p = probability(conditions)
        require(status in ("solved", "limit") and p > 0, "unexpected termination")
        leaves.append([steps, p.numerator, p.denominator])

    visit(())
    require(sum(Fraction(a, b) for _, a, b in leaves) == 1, "incomplete coverage")
    return leaves


def contrasts():
    for n in (*HISTORICAL, *(k for k in NAMES if k not in POLICIES)):
        if n != "clean_pool":
            yield "clean_pool", n
    for i in range(1, 15):
        if i != 8:
            yield "clean_pool", name(i)
    for i in range(16):
        for b in (1, 2, 4, 8):
            if not i & b and i | b != 15:
                yield name(i | b), name(i)
    yield "field", "symbolic"
    yield "field", "unplanned"


def pairs():
    # A retrospective comparison after examining every one-block addition.
    # Include all rivals, even if their priority-sensitive ranges overlap.
    seen = set()
    for a, b in contrasts():
        if (a, b) not in seen:
            yield a, b
            seen.add((a, b))
    extra = [name(i) for i in range(1, 15) if i != 8]
    for other in (*HISTORICAL, *(k for k in NAMES if k not in POLICIES), *extra):
        if other != name(11) and (name(11), other) not in seen:
            yield name(11), other


def compare(left, right, strict):
    """Costs of right minus left under common verifier priorities."""
    lo = hi = varied = differ = 0
    mean = Fraction()
    lo_mass = Fraction(1)
    for i in strict:
        a, b = left[i], right[i]
        outcomes = {}
        changed = False
        for price1, first, x in a:
            for price2, second, y in b:
                mass = probability(x+y)
                if mass:
                    changed |= first != second
                    gap = price2-price1
                    outcomes[gap] = outcomes.get(gap, Fraction()) + mass
        require(sum(outcomes.values()) == 1, "incomplete joint coverage")
        differ += changed
        varied += len(outcomes) > 1
        lo += min(outcomes)
        hi += max(outcomes)
        mean += sum(x*p for x, p in outcomes.items())
        lo_mass *= outcomes[min(outcomes)]
    return [lo, hi, str(mean), str(lo_mass), differ, varied]


def summarize(tasks, rows, methods, indices):
    catalog = {m: {} for m in methods}
    for subject in tasks:
        i = subject["id"]
        cache = {}

        def annotate(path):
            cond = []
            for j, d in path:
                if d is not None:
                    if j not in cache:
                        cache[j] = frozenset(r for r in rows[i]["ordered"]
                                            if dot(PROGRAMS[j], CODES[r]) <= 0)
                    cond.append((d, cache[j]))
            return len(path) if path[-1][1] is None else 9, path, tuple(cond)

        for m in methods:
            catalog[m][i] = [annotate(path) for path, _, _ in subject[m]]

    def table(case_ids):
        stats = {}
        for m in methods:
            counts = [catalog[m][i] for i in case_ids]
            mean = sum(cost*probability(cond) for paths in counts for cost, _, cond in paths)
            stats[m] = [sum(map(len, counts)), sum(min(x[0] for x in group) for group in counts),
                        sum(max(x[0] for x in group) for group in counts), str(mean)]
        diff = {u+"/"+v: compare(catalog[u], catalog[v], case_ids) for u, v in pairs()}
        chains = []
        for order in permutations((1, 2, 4, 8)):
            older = 0
            steps = []
            for bit in order:
                a, b = name(older | bit), name(older)
                steps.append(diff[a+"/"+b][0])
                older |= bit
            if min(steps) > 0:
                chains.append([list(order), steps])
        return dict(costs=stats, differences=diff, strict_chains=chains)

    return {group: table(indices[group]) for group in ("primary", "strict")}


def study():
    _, *rows = load_record()
    cohorts = json.loads(PRIMARY.read_bytes())
    state, _, _ = resources()
    methods = additions(state)
    paths = []
    for i in cohorts["primary"]:
        task = rows[i]
        require(280 not in task["ordered"], "guard insertion possible")
        record = {"id": i}
        for m in methods:
            record[m] = options(m, state, task["ordered"])
            if m in NAMES:
                for observed in task["rounds"]:
                    p = observed["runs"][NAMES.index(m)][1]
                    require(any(path == p for path, _, _ in record[m]), "registered path missing")
        paths.append(record)
    return paths, summarize(paths, rows, methods, cohorts)


if __name__ == "__main__":
    paths, report = study()
    require(pack(paths) == zlib.decompress(CERT.read_bytes()), "path records changed")
    require(pack(report) == TABLE.read_bytes(), "joint outcomes changed")
    print("Separate order extrema and exact means", report["primary"]["costs"]["clean_pool"])
    print("Gap against balanced", report["primary"]["differences"]["clean_pool/field"])
    print("Always improving orders", report["primary"]["strict_chains"])
