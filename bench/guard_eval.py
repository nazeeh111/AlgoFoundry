"""Execute the sealed policy against physical books and expose the failure modes."""
from collections import Counter
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.quiet_balance import dot
from algofoundry.quiet_guard import load
from algofoundry.routed import require
from bench.balance_eval import CODE, INDEX, controls, panel, submit
from bench.quiet_deploy import all_four
from bench.routed_train import pack
from verification.quiet_balance import DIGEST, PROOF, audit_proof
from verification.quiet_game import DELTA, concrete, load as read, read as certificates
from verification.quiet_guard import ordered

REPORT = Path("results/routed/guard-use.json")


def catalog():
    data = certificates()[1]
    hard = read(PROOF, DIGEST)
    return dict(game=data["books"] + data["extra"], balance=hard["books"]), hard


def deployments():
    models = controls()
    del models["pooled"]
    for name in ("uniform", "late"):
        guarded = load(name)
        require(guarded.learned == models["learned"] and guarded.reference == models[name],
                "incorrect reference")
        models["guard_"+name] = guarded
    return models


def trials(models, proof):
    paths = audit_proof(proof)
    labels = [concrete(groups) for groups in proof["books"]]
    rows = []
    for prefix, i in paths:
        order = [*prefix, *sorted(labels[i]-set(prefix))]
        choices = {k: submit(m, order)[1] for k, m in models.items()}
        for k in ("uniform", "late"):
            cost = len(choices["guard_"+k])
            require(cost <= 7 and -1 <= len(choices[k])-cost <= 4, "guard bound")
        rows.append((i, prefix, choices))
    totals, dist = {}, {}
    for k in models:
        values = [len(r[k]) for _, _, r in rows]
        totals[k] = [min(values), max(values), sum(values)]
    for k in ("uniform", "late"):
        dist[k] = sorted(Counter(len(r[k])-len(r["guard_"+k]) for _, _, r in rows).items())
    return dict(n=len(rows), costs=totals, savings=dist, digest=sha256(pack(rows)).hexdigest())


def examples(models, books):
    rows = []
    # Costs refer to either reference and its guard.
    for source, leaf, prefix, costs in (
            ("game", 13, [280, 317, 316, 279, 352], (2, 3)),
            ("balance", 16, [280, 255, 576, 353, 294, 288], (7, 3)),
            ("game", 65, [280, 255, 576, 256, 294, 318], (4, 5)),
            ("game", 65, [280, 579, 576, 256, 294, 318], (8, 5)),
            ("game", 96, [280, 576, 256, 294, 318], (6, 6))):
        groups = books[source][leaf]
        ds = concrete(groups)
        require(set(prefix) <= ds, "invalid priority")
        order = [*prefix, *sorted(ds-set(prefix))]
        runs, counts = {}, set()
        for name, m in models.items():
            answer, h = submit(m, order)
            runs[name] = h
            counts.add(all_four(groups, answer.rule))
        for k in ("uniform", "late"):
            require((len(runs[k]), len(runs["guard_"+k])) == costs, "wrong paired costs")
        require(len(counts) == 1, "different arrays")
        if costs == (4, 5):
            empty = replace(models["guard_uniform"], repairs={})
            runs["no_repairs"] = submit(empty, order)[1]
            require(len(runs["no_repairs"]) == 7, "missing negative control")
        rows.append(dict(source=source, book=leaf, prefix=prefix,
                         runs=runs, arrays=counts.pop()))
    return rows


def unordered(models, groups):
    """One common deterministic verifier need not use a common priority."""
    ds = concrete(groups)
    preference = {14512: 280, 11312: 292, 5175: 576, 8444: 576,
                  11313: 256, 5174: 294, 11345: 292}

    def ask(w):
        failures = [r for r in ds if dot(w, DELTA[r]) <= 0]
        if not failures:
            return None
        d = preference.get(INDEX[w], min(failures))
        require(d in failures, "false reply")
        return DELTA[d]

    runs = {}
    for k in ("uniform", "late", "guard_uniform", "guard_late"):
        result = models[k].search(ask)
        require(result.solved and len(result.history) == (6 if k.startswith("guard") else 4),
                "wrong non-ordered cost")
        runs[k] = [[INDEX[w], None if d is None else CODE[d]] for w, d in result.history]
    require(not ordered(runs["uniform"][:-1]+runs["guard_uniform"][:-1]), "expected cycle")
    return dict(source="game", book=96, runs=runs)


def run():
    books, proof = catalog()
    models = deployments()
    return dict(examples=examples(models, books), unordered=unordered(models, books["game"][96]),
                stress=trials(models, proof), panel=panel(models))


if __name__ == "__main__":
    results = run()
    if sys.argv[1:] == ["--json"]:
        print(pack(results).decode(), end="")
    else:
        require(not sys.argv[1:] and pack(results) == REPORT.read_bytes(), "execution changed")
        print("Stress totals", results["stress"]["costs"])
        print("Savings", results["stress"]["savings"])
        print("Exposed panel", results["panel"]["policies"])
        for row in results["examples"]:
            print(row["source"], row["book"], "arrays", row["arrays"],
                  {k: len(v) for k, v in row["runs"].items()})
