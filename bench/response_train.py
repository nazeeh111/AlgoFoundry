"""Learn to choose the next calibration for short integer decision programs.

A calibration buys a whole earlier row. The lab finds the best admissible
coefficient and period on that row. Training enumerates all rows that
could strictly improve the exact baseline. The history contains the
inspection order, charges, winners, and every update to the deployed rule.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from math import comb
from pathlib import Path
from time import process_time
import json
import os
import sys
import zlib

for name in ("VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[name] = "1"
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from algofoundry.response_search import (actions, after, order, key, require, compile_program,
                                         Q, FEATURES)

FAMILIES = (("translation", "composition", "square"),
            ("walk", "return", "bessel"),
            ("partitions", "product", "alternating", "coupled", "varying"))
GROUPS = ("counts", "paths", "products")
DEST = Path("results/response")
MODEL = Path("model/response.json")
CAP = 59
WIDTH = len(FEATURES)
STEPS = 120
UNIT = 10000


def pack(v):
    return (json.dumps(v, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()


def digest(v):
    return sha256(pack(v)).hexdigest()


def library(family, parameter, stop=44):
    """Exposed teaching mechanisms. All matrices are unit lower triangular."""
    p = parameter
    triangle = [(1,)]
    for i in range(1, stop+1):
        row = []
        old = triangle[-1]+(0,0)
        for j in range(i+1):
            a = old[j-1] if j else 0
            b, c = old[j], old[j+1]
            if family == "translation":
                x = comb(i,j)*p**(i-j)
            elif family == "composition":
                x = comb(i-1,j-1)*p**(i-j) if j else 0
            elif family == "square":
                x = comb(i,j)**2
            elif family == "walk":
                x = a+p*b+c
            elif family == "return":
                x = a+p*b+(j+1)*c
            elif family == "bessel":
                x = a+(2*j+p)*b+(j+1)**2*c
            elif family == "partitions":
                x = a+(j+p)*b
            elif family == "product":
                x = a+(i-1+p)*b
            elif family == "alternating":
                x = a+(i%2+p)*b
            elif family == "coupled":
                x = a+(1+(i+j*p)%5)*b+((i+j)%3)*c
            elif family == "varying":
                x = a+((i+i*i+p*j)%7)*b+((p+2*j*i)%5)*c
            else:
                raise ValueError("unknown family")
            row.append(x)
        triangle.append(tuple(row))
    return tuple(triangle)


def course():
    """Chronological order, dropping repeated terminal inputs everywhere."""
    seen = set()
    for stage, families in enumerate(FAMILIES):
        for family in families:
            for parameter in ((1,) if family == "square" else (1,2,3)):
                triangle = library(family, parameter)
                for n in range(7, len(triangle)):
                    if triangle[n] in seen:
                        continue
                    seen.add(triangle[n])
                    yield stage, family, parameter, triangle[:n+1]


def proposal(model_weights):
    return dict(scale=UNIT, weights=[int(round(a*UNIT)) for a in model_weights],
                features=list(FEATURES))


def episode(model, matrix):
    """No hidden rows are input to the policy that proposes the agenda."""
    initial, candidates = actions(matrix[-1], CAP)
    agenda = order(candidates, key(model))
    bins = defaultdict(list)
    for i, act in enumerate(candidates):
        bins[act.time].append((i, act))
    outcomes = np.zeros(len(candidates), dtype=np.int32)
    observations = []
    incumbent = initial
    for t in agenda:
        measured = matrix[t]
        options = []
        for index, option in bins[t]:
            price, u = after(option, measured)
            outcomes[index] = max(0, initial.reads-price)
            options.append((price,option.p,u))
        best = min(options)
        if best[0] < incumbent.reads:
            incumbent = compile_program(matrix[-1], best[1], t, best[2], measured)
            require(incumbent.reads == best[0], "price")
        observations.append([t,*best,incumbent.reads])
    logged = [initial.reads, initial.period, observations, digest(outcomes.tolist())]
    if initial.reads == incumbent.reads:
        return logged, None
    return logged, (np.asarray([a.features for a in candidates], dtype=np.int32), outcomes)


def dataset(items, shuffle=False, ablate=()):
    """One training distribution per terminal input with an improving action."""
    xs, targets, lengths = [], [], []
    for index, (features, gains) in enumerate(items):
        x = features.astype(np.float64)/Q
        if ablate:
            x[:,ablate] = 0.
        label = gains.astype(np.float64)
        if shuffle:
            # Deterministic within-problem negative control.
            seq = sorted(range(len(gains)), key=lambda j:
                         sha256(f"permute/{index}/{j}".encode()).digest())
            label = label[seq]
        xs.append(x)
        targets.append(label/label.sum())
        lengths.append(len(gains))
    require(lengths, "empty teaching block")
    return np.vstack(xs), np.concatenate(targets), np.asarray(lengths)


def losses(logits, target, lengths):
    start = np.cumsum(lengths)-lengths
    high = np.maximum.reduceat(logits, start)
    logp = (logits-np.repeat(high,lengths)).clip(-150,0)
    norm = np.add.reduceat(np.exp(logp), start)
    logp -= np.repeat(np.log(norm), lengths)
    return (-float(target@logp)/len(lengths), (target-np.exp(logp))/len(lengths))


def fit(examples, initial=None, *, steps=STEPS, shuffle=False, ablate=(), nonlinear=False):
    """Listwise likelihood with fixed batch updates and explicit checkpoint rounding."""
    x, y, lengths = dataset(examples, shuffle, ablate)
    if nonlinear:
        # Fixed random start. Hidden maps are fitted along with the output.
        from math import isqrt
        hidden = 8
        params = np.array([(int.from_bytes(sha256(f"tanh/{j}".encode()).digest()[:4],"big")
                            /2**31-1)/isqrt(WIDTH) for j in range((WIDTH+2)*hidden)])
    elif initial is None:
        params = np.zeros(WIDTH)
    else:
        params = np.asarray(initial["weights"],float)/UNIT
    m = np.zeros_like(params)
    v = np.zeros_like(params)
    trace = []
    for step in range(steps):
        if nonlinear:
            left = params[:WIDTH*hidden].reshape((WIDTH,hidden))
            middle = np.tanh(x@left+params[-2*hidden:-hidden])
            right = params[-hidden:]
            loss, g = losses(middle@right,y,lengths)
            delta = g[:,None]*right[None,:]*(1-middle**2)
            gradient = np.concatenate(((x.T@delta).ravel(), delta.sum(0), middle.T@g))
        else:
            loss, g = losses(x@params,y,lengths)
            gradient = x.T@g
        gradient -= .004*params
        m = .8*m + .2*gradient
        v = .97*v + .03*gradient*gradient
        params += (.035 if nonlinear else .11)*m/(np.sqrt(v)+.002)
        if not nonlinear and steps == STEPS and not shuffle and not ablate:
            trace.append([round(loss*10**7),proposal(params)["weights"]])
    if nonlinear:
        out = dict(hidden=hidden, scale=UNIT, weights=proposal(params)["weights"])
    else:
        out = proposal(params)
    return out, trace


def train():
    stages = [[],[],[]]
    records = []
    policy = proposal([0]*WIDTH)
    initial = policy
    summary = []
    fits = []
    for stage in range(3):
        bill = Counter()
        for block, family, setting, matrix in course():
            if block != stage:
                continue
            log, example = episode(policy, matrix)
            records.append([stage, family, setting, len(matrix)-1, digest(matrix[-1]), log])
            first = log[2][0][-1] if log[2] else log[0]
            bill.update(episodes=1, purchases=len(log[2]), base=log[0], first=first)
            if example is not None:
                stages[stage].append(example)
                bill.update(improvable=1, available=log[0]-log[2][-1][-1])
        policy, trace = fit(sum(stages[:stage+1], []), policy)
        fits.append(trace)
        summary.append(dict(bill))
        print(GROUPS[stage], dict(bill), "pre-update losses", trace[0][0], trace[-1][0],
              flush=True)
    names = ("initial","counts","paths","final")
    policies = {names[0]:initial, **{name:dict(initial, weights=seq[-1][1])
                                    for name, seq in zip(names[1:],fits,strict=True)}}
    mixed = sum(stages, [])
    for label, items in zip(GROUPS, stages, strict=True):
        policies[label+"_alone"] = fit(items, steps=3*STEPS)[0]
    policies["pooled"] = fit(mixed, steps=3*STEPS)[0]
    policies["permuted"] = fit(mixed, steps=3*STEPS, shuffle=True)[0]
    policies["no_shift"] = fit(mixed, steps=3*STEPS, ablate=tuple(range(29,43)))[0]
    policies["no_time"] = fit(mixed, steps=3*STEPS, ablate=tuple(range(17)))[0]
    reverse = initial
    for i in (2,1,0):
        reverse = fit(sum(stages[i:], []), reverse)[0]
    policies["reverse"] = reverse
    policies["neural"] = fit(mixed, steps=3*STEPS, nonlinear=True)[0]
    require(policy == policies["final"], "wrong final model")
    return policy, dict(summary=summary, policies=policies, updates=fits, episodes=records)


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("--record", action="store_true")
    opts = p.parse_args()
    start = process_time()
    model, data = train()
    print("training CPU seconds", round(process_time()-start, 4))
    files = [(MODEL,pack(model)),(DEST/"training.zlib",zlib.compress(pack(data),9))]
    if opts.record:
        require(not any(p.exists() for p,_ in files), "refuse to overwrite earlier runs")
        DEST.mkdir(exist_ok=True)
        for path, raw in files:
            with path.open("xb") as f:
                f.write(raw)
    for path, raw in files:
        stored = path.read_bytes()
        require((stored == raw if path == MODEL else zlib.decompress(stored) == pack(data)),
                "different training result "+str(path))
        print(path,len(stored),sha256(stored).hexdigest())


if __name__ == "__main__":
    main()
