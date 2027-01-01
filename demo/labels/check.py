"""Exercise the actual inline JavaScript on every book and reply-order setting."""
from pathlib import Path
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from algofoundry.quiet_acquire import load, system, IDS
from algofoundry.quiet_active import load as fitted
from bench.acquire_fit import oracle
from verification.acquire import lower
from verification.quiet_game import concrete, solutions, check
from verification.quiet_balance import IDX


def verify():
    replay = json.loads(subprocess.check_output(["node", str(HERE/"check.cjs")]))
    check(replay["weights"] == list(fitted().counts) and replay["ids"] == list(IDS), "wrong model")
    data, model, sys0 = lower(), load(), system()
    center = data["base"]
    cases = [center, *[center[:i]+center[i+1:] for i in range(6)],
             *[center+[g] for g in data["add"]]]
    trials = []
    for item in replay["output"]:
        key, mode, order = item["key"], item["priority"], item["order"]
        ds = concrete(cases[key])
        expected = [sorted(ds), sorted(ds, reverse=True), sorted(ds, key=lambda d: (d*163) % 733)]
        check(order == expected[mode], "wrong instrument or priority")
        verify_one, calls = oracle(order)
        labels = model.recover(verify_one)
        check(calls == [v[:2] for v in item["steps"]], "candidate or reply changed")
        rows, cols, hit = sys0.all_rows, sys0.all_replies, 0
        for j, d, status in item["steps"]:
            k = sys0.reps.index(j)
            if d is None:
                cols &= sys0.possible[k]
            else:
                small = rows & sys0.support[d]
                rows = (next(y for y in sys0.negative(rows, cols, k) if small & y == small)
                        if small else 0)
            rows, cols, extra = sys0.normalize(rows, cols)
            hit |= extra
            opened, yes = sys0.expand(rows), sys0.expand(hit)
            actual = "".join("2" if yes >> i & 1 else "1" if opened >> i & 1 else "0"
                             for i in range(len(IDS)))
            check(status == actual, "wrong tile labels")
        truth = solutions(ds)
        check(not rows and labels.identifiers() == tuple(j for j in IDS if truth >> IDX[j] & 1),
              "wrong solution set")
        trials.append(len(calls))
    check(len(trials) == 30 and min(trials[:3]) >= 9, "missing demonstrations")
    print("Verified", len(trials), "runs,", sum(trials), "decisions,", sum(trials)*644, "labels")
    print("Calls", trials)


if __name__ == "__main__":
    verify()
