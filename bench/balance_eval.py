"""Execute the fitted model on all lower-proof paths and the exposed panel.

The matched path pairs are stress tests. Neither collection is a fresh
sample from a deployment distribution. A proof path fixes a specific
book and a common verifier order, even if a search takes another path.
"""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.quiet_balance import IDS, ACTIONS, PROGRAMS, Prior, dot, load, problem
from algofoundry.routed import require
from bench.balance_fit import fit, transfer
from bench.quiet_deploy import all_four, no_queries
from bench.routed_train import pack
from verification.quiet_balance import DIGEST, PROOF, audit_proof
from verification.quiet_game import concrete, DELTA, load as read, read as certificates
from verification.quiet_orders import primaries
from verification.quiet_panel import witnesses

OUTPUT = Path("results/routed/balance-use.json")
INDEX = dict(zip(ACTIONS, IDS, strict=True))
CODE = {d: z for z, d in enumerate(DELTA)}


def controls():
    warm, log = fit()
    early, middle, late = (block["counts"] for block in log["stages"])
    total = [a+b+c for a, b, c in zip(early, middle, late, strict=True)]
    zero = [0]*75
    models = dict(uniform=Prior((2,)*75), late=transfer(zero, late),
                  pooled=transfer(zero, total), learned=load())
    require(models["learned"] == warm and models["late"] == models["pooled"],
            "matched-control disagreement")
    return models


def submit(policy, order, feasible=True):
    def ask(w):
        return next((DELTA[z] for z in order if dot(w, DELTA[z]) <= 0), None)
    result = policy.search(ask)
    require(result.solved == feasible, "wrong decision")
    return result, [[INDEX[w], None if d is None else CODE[d]] for w, d in result.history]


def path_order(prefix, groups):
    return [*prefix, *sorted(concrete(groups)-set(prefix))]


def pairs(models, artifact):
    paths = audit_proof(artifact)
    table = {}
    for path, leaf in paths:
        groups = artifact["books"][leaf]
        order = path_order(path, groups)
        histories = {name: submit(m, order)[1] for name, m in models.items()}
        table[(leaf, path)] = histories
    rows = {}
    for name in models:
        values = [len(t[name]) for t in table.values()]
        rows[name] = [min(values), max(values), sum(values)]
    require(all(rows[n][1] == (7 if n == "learned" else 8) for n in models),
            "unattained stress boundary")

    def change(key):
        h = table[key]
        return len(h["late"])-len(h["learned"])
    # Include a path forcing eight calls, and actively seek reverse transfer.
    worst = [key for key, row in table.items() if len(row["late"]) == 8]
    selected = [min(worst, key=lambda k: (-change(k), k)), min(table, key=lambda k: (change(k), k))]
    traces = []
    for leaf, path in selected:
        groups = artifact["books"][leaf]
        order = path_order(path, groups)
        counts = set()
        for name, policy in models.items():
            decision, history = submit(policy, order)
            require(history == table[leaf, path][name], "nonrepeatable path")
            counts.add(all_four(groups, decision.rule))
        require(len(counts) == 1, "four-event history count")
        traces.append(dict(book=leaf, prefix=path, changes=change((leaf, path)),
                           count=counts.pop(), runs=table[leaf, path]))
    return dict(n=len(paths), costs=rows, examples=traces,
                differences=sorted(Counter(map(change, table)).items()))


def panel(models):
    results, count = [], 0
    for i, row, included in primaries():
        histories = {}
        if included:
            labels, arrays = witnesses(row["book"])
            count += len(arrays)
        for name, policy in models.items():
            result, h = submit(policy, row["feedback"], bool(row["solutions"]))
            histories[name] = h
            if included:
                for observation in arrays.values():
                    ans = result.rule.explain(row["book"]["key"][1], observation, 0,
                                              labels.__getitem__, no_queries)
                    require(ans.site == 1 and not ans.joins, "incorrect deployed result")
        results.append((i, included, histories))
    def compare(m):
        return [sum(len(h[m]) for _, k, h in results if k),
                sum(len(h[m]) for _, _, h in results),
                sum(h[m] != h["learned"] for _, k, h in results if k)]
    return dict(n=len(results), arrays=count, policies={m: compare(m) for m in models},
                digest=sha256(pack(results)).hexdigest())


def extremes(models):
    """Realize both endpoints of the paired gap with fixed failure orders."""
    books = certificates()[1]["books"]
    result = []
    for leaf, order, cost in ((13, [280, 317, 316, 279, 352], [2, 6]),
                              (61, [467, 568, 256, 295, 576, 291], [7, 3])):
        groups = books[leaf]
        require(set(order) <= concrete(groups), "invalid shared order")
        histories = {}
        counts = set()
        for name in ("late", "learned"):
            answer, h = submit(models[name], path_order(order, groups))
            counts.add(all_four(groups, answer.rule))
            histories[name] = h
        require(list(map(len, histories.values())) == cost and len(counts) == 1, "paired endpoints")
        result.append(dict(book=leaf, prefix=order, count=counts.pop(), runs=histories))
    return result


def states(model):
    """Compute depth using the deployment API and the published support rule."""
    spec = problem()
    @lru_cache(None)
    def visit(s):
        j, limit = model.choose(s)
        children = [s & b for d, b in spec.support.items() if dot(PROGRAMS[j], d) <= 0]
        require(max((model.weight(c) for c in children), default=0) == limit
                and s not in children, "risk error")
        return 1 + max((visit(c) for c in children if c), default=0)
    result = [visit(spec.initial), visit.cache_info().currsize]
    visit.cache_clear()
    return result


def run():
    models = controls()
    proof = read(PROOF, DIGEST)
    return dict(depths={n: states(p) for n, p in models.items()},
                probe=pairs(models, proof), panel=panel(models), extremes=extremes(models))


if __name__ == "__main__":
    data = run()
    if sys.argv[1:] == ["--json"]:
        print(pack(data).decode(), end="")
    else:
        require(sys.argv[1:] == [] and pack(data) == OUTPUT.read_bytes(), "execution changed")
        print("Deployment checks", data["depths"])
        print("Stress totals", data["probe"]["costs"], "paired savings", data["probe"]["differences"])
        print("Exposed panel", data["panel"])
