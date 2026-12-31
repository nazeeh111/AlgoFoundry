"""Learn a prior from the signed course. No symbolic targets or game DP."""
from hashlib import sha256
from pathlib import Path
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.quiet_balance import MODEL, PROGRAMS, Prior, dot, problem
from algofoundry.routed import require
from bench.quiet_fit import source
from bench.routed_train import pack

LOG = Path("results/routed/balance-fit.zlib")


def fit_counts():
    """Each successful program receives one vote per labeled source example."""
    menu = problem().menu
    stages = []
    for n, examples in source():
        counts = [0] * len(menu)
        changes = []
        for index, ds in examples:
            accepted = 0
            for i, j in enumerate(menu):
                if all(dot(PROGRAMS[j], d) > 0 for d in ds):
                    counts[i] += 1
                    accepted |= 1 << i
            changes.append([index, format(accepted, "x")])
        stages.append(dict(n=n, updates=changes, counts=counts))
    return stages


def transfer(early, late):
    """Move one vote to the best new solver from its strongest older rival.

    Compare the other solvers first by earlier hits, then by new hits.
    The simplest program wins any remaining tie. Zeroing the early counts
    gives the matched last-block-only control.
    """
    require(len(early) == len(late) == 75, "wrong ranking size")
    gain = max(range(75), key=late.__getitem__)
    loss = max((i for i in range(75) if i != gain), key=lambda i: (early[i], late[i]))
    mass = [2] * 75
    mass[gain] += 1
    mass[loss] -= 1
    return Prior(tuple(mass))


def fit():
    data = fit_counts()
    small, middle, last = [s["counts"] for s in data]
    old = [a+b for a, b in zip(small, middle, strict=True)]
    model = transfer(old, last)
    return model, dict(menu=problem().menu, stages=data)


def replay():
    model, log = fit()
    raw = pack(model.mass)
    require(raw == MODEL.read_bytes(), "fit mismatch")
    require(pack(log) == zlib.decompress(LOG.read_bytes()), "fit history mismatch")
    print("Fit", len(raw), "bytes", sha256(raw).hexdigest())
    for stage in log["stages"]:
        print(stage["n"], "events", len(stage["updates"]), "updates, peak", max(stage["counts"]))
    print("Changed masses", [(j, m) for j, m in zip(log["menu"], model.mass, strict=True) if m != 2])


if __name__ == "__main__":
    replay()
