"""Small, reproducible access and timing study on already materialized traces.

Run without options to replay the trace values and deterministic costs.
Use --measure to print fresh process times. Pass --record as well to
create a missing record. Reported time samples are observations.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import process_time_ns as clock
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.endpoint import Plan, exact_linear_cost, require

CASES = ((3, 17), (5, 67), (5, 127), (7, 137))
NAMES = ("full", "residue", "pair", "pair_checked")
FILE = Path("results/endpoint/cost.json")
DIM = 6
REPEATS = 7
BATCH = 60


def instances(n):
    """One dense trace each from a dispersed, alternating and concentrated input."""
    for case in range(3):
        if case == 0:
            draws = [int.from_bytes(sha256(f"array-{n}-{j}".encode()).digest()[:3], "little")
                     for j in range(n+1)]
            result = [(v%DIM, (-2, -1, 1, 2)[v//DIM%4]) for v in draws]
        elif case == 1:
            result = [(j%DIM, (-1)**j*(1+j%2)) for j in range(n+1)]
        else:
            result = [(0, 2*(-1)**j) for j in range(n)]+[(5, 1)]
        yield result


def build(y):
    """Build the actual vectors by forward differencing, including every interior row."""
    out = []
    for c in range(DIM):
        a = [x if j == c else 0 for j, x in y]
        z = []
        while a:
            z.append(a[0])
            a = [v-u for u, v in zip(a, a[1:])]
        out.append(z)
    return list(zip(*out))


def size(row):
    """Payload bits, one sign bit per integer. Excludes indexing and delimiters."""
    return sum(v.bit_length()+1 for v in row)


def winner(values):
    high = max(values)
    require(values.count(high) == 1, "tie")
    return values.index(high)


def prepare(k, p):
    plan = Plan(k, p)
    require(plan.certified, "uncertified order")
    n = plan.n
    cost, m = exact_linear_cost(n)
    full = [(0, 1)]
    for i in range(n):
        full.append((i+1, full[-1][1]*(n-i)//(i+1)))
    residue = [(i, w%m) for i, w in full if w%m]
    require(len(residue) == cost, "wrong compiled support")
    u = plan.scale
    s = (-1)**n

    def measure(read):
        values = [0]*DIM
        for i, w in full:
            row = read(i)
            for c in range(DIM):
                values[c] += w*row[c]
        return winner(list(map(abs, values)))

    def modular(read):
        values = [0]*DIM
        for i, w in residue:
            row = read(i)
            for c in range(DIM):
                values[c] += w*row[c]
        return winner([int(v%m != 0) for v in values])

    def pair(read):
        a, b = read(0), read(n)
        out = [(u*(y-s*x))%p for x, y in zip(a, b)]
        return winner([min(t, p-t) for t in out])

    return m, dict(full=measure, residue=modular, pair=pair, pair_checked=plan.select)


def timed(fn, samples):
    start = clock()
    check = 0
    for _ in range(BATCH):
        for z, _ in samples:
            check += fn(z.__getitem__)
    elapsed = clock()-start
    require(check == BATCH*sum(truth for _, truth in samples), "timed output changed")
    return elapsed


def case(k, p, measure):
    n = k*p
    start = clock()
    m, engines = prepare(k, p)
    setup = clock()-start
    start = clock()
    samples = [(build(y), y[-1][0]) for y in instances(n)]
    creation = clock()-start
    data = dict(k=k, p=p, summary_modulus=m, cases=[])
    for z, truth in samples:
        blob = json.dumps(z, separators=(",", ":")).encode()
        result = dict(truth=truth, trace_sha256=sha256(blob).hexdigest(), measurements={})
        for mode in NAMES:
            visits = []
            def read(i):
                visits.append(i)
                return z[i]
            require(engines[mode](read) == truth, ("wrong sensor", n, mode, truth))
            require(len(set(visits)) == len(visits), "duplicate probe")
            if mode.startswith("pair"):
                require(visits == [0,n], "unexpected access")
            result["measurements"][mode] = [len(visits), sum(size(z[i]) for i in visits)]
        data["cases"].append(result)
    if not measure:
        return data
    for fn in engines.values():
        for z, truth in samples:
            require(fn(z.__getitem__) == truth, "warmup")
    times = {k: [] for k in NAMES}
    for t in range(REPEATS):
        for j in range(len(NAMES)):
            mode = NAMES[(j+t)%len(NAMES)]
            times[mode].append(timed(engines[mode], samples))
    data["timing"] = dict(build_ns=creation, all_setup_ns=setup, ns=times, samples=BATCH*len(samples))
    return data


def describe(data):
    for rec in data:
        n = rec["k"]*rec["p"]
        tm = rec["timing"]
        require(tm["samples"] == BATCH*len(rec["cases"]) and set(tm["ns"]) == set(NAMES),
                "timing record incomplete")
        for key in ("build_ns", "all_setup_ns"):
            require(type(tm[key]) is int and tm[key] > 0, "invalid setup time")
        print("order", n, "build ms", round(tm["build_ns"]/10**6, 2),
              "all setup ms", round(tm["all_setup_ns"]/10**6, 3))
        for mode in NAMES:
            durations = tm["ns"][mode]
            require(len(durations) == REPEATS and all(type(x) is int and x > 0 for x in durations),
                    "timing observations")
            reads, widths = zip(*(x["measurements"][mode] for x in rec["cases"]))
            require(len(set(reads)) == 1, "variable schedule")
            ns = median(durations)/tm["samples"]
            print(mode, "reads", reads[0], "total bits", sum(widths), "median ns", round(ns))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--measure", action="store_true")
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    require(not args.record or (args.measure and not FILE.exists()), "use a new output")
    data = []
    for k, p in CASES:
        data.append(case(k, p, args.measure))
        print("verified", k*p, flush=True)
    if args.record:
        FILE.parent.mkdir(exist_ok=True)
        with FILE.open("x") as f:
            json.dump(data, f, sort_keys=True, separators=(",", ":"))
            f.write("\n")
    if args.measure:
        describe(data)
    else:
        original = json.loads(FILE.read_bytes())
        without = [{k:v for k,v in item.items() if k != "timing"} for item in original]
        require(data == without, "different access or trace")
        describe(original)


if __name__ == "__main__":
    main()
