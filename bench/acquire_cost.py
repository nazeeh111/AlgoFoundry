"""Cost controls for the all-label oracle. Every answer is actually queried."""
from hashlib import sha256
from pathlib import Path
from time import process_time_ns
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.quiet_acquire import CODE, CODES, IDS, PROGRAMS, system, load
from algofoundry.quiet_rank import first
from algofoundry.routed import require
from bench.acquire_fit import curriculum, load_record, one_sided, oracle, ORDER, passes
from bench.routed_train import pack

REPORT = Path("results/routed/acquire-cost.json")


def compare(sets, learner, group):
    game = system()
    names = ("sweep", "eliminate", "simple", "smallest", "greedy", "certified")
    narrow = sorted(range(len(game.reps)), key=lambda i: game.possible[i].bit_count())
    durations = {k: 0 for k in names}
    ledger = {k: [] for k in names}

    def run(ds, tag):
        if tag == "eliminate":
            return one_sided(ds)
        query, paid = oracle(ds)
        if tag == "sweep":
            found = sum(1 << i for i, j in enumerate(IDS) if query(PROGRAMS[j]) is None)
        elif tag == "certified":
            found = learner.recover(query).positives
        else:
            # The three direct controls keep exact children on rejection
            # and never use a covering approximation or a stored edit.
            rows, cols = game.all_rows, game.all_replies
            found = 0
            while True:
                rows, cols, certain = game.normalize(rows, cols)
                found |= game.expand(certain)
                if not rows:
                    break
                if tag == "smallest":
                    i = next(j for j in narrow if rows >> j & 1)
                else:
                    i = first(rows) if tag == "simple" else game.default(rows, cols)
                result = query(PROGRAMS[game.reps[i]])
                if result is None:
                    cols &= game.possible[i]
                else:
                    rows &= game.support[CODE[result]]
        return len(paid), found

    for j, ds in enumerate(sets):
        index = j % len(names)
        solutions = []
        for tag in (*names[index:], *names[:index]):
            start = process_time_ns()
            count, answer = run(ds, tag)
            durations[tag] += process_time_ns()-start
            solutions.append(answer)
            ledger[tag].append(count)
        require(len(set(solutions)) == 1, "different training labels")
    print(group, "process ns", durations)
    return dict(digest=sha256(pack(ledger)).hexdigest(),
                costs={k: [sum(v), max(v)] for k, v in ledger.items()})


def measure():
    start = process_time_ns()
    learner = load()
    game = system()
    for d in CODES:
        passes(d)
    print("Shared initialization ns", process_time_ns()-start)
    groups = list(curriculum())
    dev = [ds for i in ORDER[:3] for _, ds in groups[i]]
    _, *books = load_record()
    results = {}
    for key, sets in (("fit", dev), ("panel", [r["ordered"] for r in books]),
                      ("reverse", [r["ordered"][::-1] for r in books])):
        # Use the same grammar caches within each collection. Never keep
        # answers. Clear computed states between collections.
        game.normalize.cache_clear()
        game.negative.cache_clear()
        game.default.cache_clear()
        results[key] = compare(sets, learner, key)
        print(key, results[key]["costs"])
    return pack(results)


if __name__ == "__main__":
    raw = measure()
    require(not sys.argv[1:] and raw == REPORT.read_bytes(), "different cost controls")
