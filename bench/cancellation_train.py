"""Train and archive small exact programs. No deployment task is loaded."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from time import process_time
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.cancellation import Synthesizer, lesson, require


def transport(z, left, right):
    """Evolve a one-dimensional field for len(z)-1 local averaging steps."""
    while len(z) > 1:
        z = [left*a+right*b for a, b in zip(z, z[1:])]
    return z[0] == 0


def words(z, left, right):
    """Literally visit all words, paying by the number of high letters."""
    def spread(steps, n):
        if not steps:
            return z[n]
        return sum(spread(steps-1, n+int(j >= left)) for j in range(left+right))
    return spread(len(z)-1, 0) == 0


COURSE = (
    ("field", transport, ((2, 1), (1, 2)), 5),
    ("words", words, ((3, 1), (2, 3)), 4),
    ("expanded", words, ((1, 4), (3, 2), (4, 3)), 4)
)


def run(stages, predict=True):
    learner = Synthesizer()
    # Symmetric sum as initial executable proposal.
    current = {"order": 0, "weights": [1, 1]}
    versions, history, checkpoints = [current], [], []
    for stage in stages:
        family, oracle, settings, last = COURSE[stage]
        bill = Counter()
        for p, q in settings:
            for length in range(2, last+1):
                for index in range(length):
                    context = length, index, p, q
                    updated, log = lesson(learner, current, context, oracle, predict)
                    changed = updated != current
                    if changed:
                        versions.append(updated)
                        current = updated
                    bill.update(calls=len(log), contexts=1, updates=int(changed))
                    history.append([stage, list(context), log, len(versions)-1])
        checkpoints.append(dict(family=family, program=len(versions)-1,
                                dimensions=learner.dimensions(), **bill))
    return dict(checkpoints=checkpoints, programs=versions, history=history)


def train():
    sessions = {"growing": run((0, 1, 2)), "no_prediction": run((0, 1, 2), False),
                "words_only": run((1, 2)), "expanded_only": run((2,)),
                "reverse": run((2, 1, 0))}
    final = sessions["growing"]["programs"][-1]
    return sessions, final


def canonical(x):
    return (json.dumps(x, sort_keys=True, separators=(",", ":")) + "\n").encode()


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--init", action="store_true", help="create missing outputs exclusively")
    args = parser.parse_args()
    start = process_time()
    results, model = train()
    pairs = ((Path("results/cancellation/training.json"), results),
             (Path("model/cancellation.json"), model))
    for k, fit in results.items():
        print(k, len(fit["programs"]), fit["checkpoints"], flush=True)
    print("CPU", process_time()-start, "seconds")
    if args.init:
        require(not any(p.exists() for p, _ in pairs), "an output already exists")
        for path, value in pairs:
            path.parent.mkdir(exist_ok=True)
            with path.open("xb") as stream:
                stream.write(canonical(value))
    for path, value in pairs:
        require(path.read_bytes() == canonical(value), "different training result "+str(path))
