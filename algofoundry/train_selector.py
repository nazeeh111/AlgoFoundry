"""Exact differentiable marginalization of 768 latent message programs."""
from itertools import product
from pathlib import Path
from time import process_time
import argparse
import numpy as np

from .compress import bridge, ring, reconstruct, write
from .grow import materialize
from .grow_test import field
from .selector import WIDTHS, decode, prepare, messages, readout
from .teaching_pair import pack
from verification.structures import independent

SEEDS = [101,211,307,401,503]
SPACE = np.asarray(list(product(*(range(n) for n in WIDTHS))),dtype=np.int16)
OFFSETS = np.cumsum((0,)+WIDTHS)
SLOTS = SPACE+OFFSETS[None,:-1]
ONEHOT = np.zeros((len(SPACE),sum(WIDTHS)))
ONEHOT[np.arange(len(SPACE))[:,None],SLOTS] = 1


def all_queries(instance):
    schedule, ports = instance
    # Every shared encoder is executed only once.
    out = []
    for enc in product(*(range(n) for n in WIDTHS[:3])):
        groups = set(readout(messages(schedule,enc),ports))
        out.extend([int(any(r[j] for j in groups)) for r in product((0,1),repeat=4)])
    return np.array(out)


def examples():
    first = materialize(1338)
    records = []
    inputs = []
    for j in range(4):
        tree = tuple(bridge(5 if i<j else 6, (ring(7),)) for i in range(3))
        t = pack("selector-lesson-"+str(j),[tree])
        taps = [e[2] for e in t.edges]
        graph = reconstruct(taps)
        score = field(first,graph)
        top = [i for i,z in enumerate(score) if z==max(score)]
        # Only a single bit is exposed to the trainable selector.
        best, forced = independent(graph)
        answer = int(any(forced[i]<best for i in top))
        records.append(dict(j=j,taps=taps,proposals=top,bit=answer,
                            auditing_only=dict(best=best,forced=forced)))
        inputs.append(prepare(graph,top))
    return records,inputs


def split(w):
    return [w[i:j].tolist() for i,j in zip(OFFSETS,OFFSETS[1:])]


def quantities(w, mask):
    """Negative log mass and derivative over jointly consistent settings."""
    if not mask.any():
        raise ValueError("no compatible settings")
    total = ONEHOT @ w
    def expected(subset):
        top = np.max(subset)
        mass = np.exp(subset-top)
        z = mass.sum()
        return top+np.log(z), mass/z
    z, p = expected(total)
    y, q = expected(total[mask])
    diff = p.copy()
    diff[mask] -= q
    return float(z-y), diff @ ONEHOT


def fit(scores, bits, order, seed):
    w = np.random.default_rng(seed).normal(0,.02,size=sum(WIDTHS))
    m = np.zeros_like(w)
    v = np.zeros_like(w)
    live = np.ones(len(SPACE),dtype=bool)
    steps = 0
    def checkpoint():
        logits = split(w)
        return dict(architecture="AF-selector-1",seed=seed,steps=steps,
                    logits=logits,code=list(decode(logits)))
    versions = [checkpoint()]
    history = []
    for j in order:
        live &= scores[j]==bits[j]
        values = []
        for _ in range(96):
            value,grad = quantities(w,live)
            values.append(value)
            steps += 1
            m = .9*m+.1*grad
            v = .999*v+.001*grad*grad
            w -= .12*(m/(1-.9**steps))/(np.sqrt(v/(1-.999**steps))+1e-8)
        current = checkpoint()
        idx = np.flatnonzero(np.all(SPACE==current["code"],axis=1)).item()
        versions.append(current)
        history.append(dict(j=j,answer=bits[j],loss=values,after=quantities(w,live)[0],
                            remaining=int(live.sum()),match=bool(live[idx])))
    return dict(versions=versions,history=history)


def collect(out):
    out.mkdir(parents=True,exist_ok=True)
    records,inputs = examples()
    bits = [x["bit"] for x in records]
    if bits != [0,0,0,1]:
        raise ValueError("pilot answer contradicted")
    scores = np.stack([all_queries(q) for q in inputs])
    counts = []
    for k in range(16):
        live = np.ones(len(SPACE),dtype=bool)
        for j in range(4):
            if k>>j & 1:
                live &= scores[j]==bits[j]
        counts.append(int(live.sum()))
    fits = SPACE[(scores[1:]==np.array(bits[1:])[:,None]).all(axis=0)].tolist()
    print("four answers",bits,"versions",counts,"three-lesson settings",fits,flush=True)
    manifest = {}
    manifest["inputs.json"] = write(out/"inputs.json",records)
    manifest["pilot.json"] = write(out/"pilot.json",dict(counts=counts,fits=fits,
            outputs=scores.tolist(),widths=list(WIDTHS)))
    for tag,answers,order in [("learn",bits,[1,2,3]),("repeat",bits,[1,1,1]),("shuffle",[0,0,1,0],[1,2,3])]:
        runs = [fit(scores,answers,order,seed) for seed in SEEDS]
        manifest[tag+".json"] = write(out/(tag+".json"),runs)
        print(tag,[r["versions"][-1]["code"] for r in runs],flush=True)
        if tag=="learn":
            manifest["selected.json"] = write(out/"selected.json",runs[0]["versions"][-1])
    write(out/"freeze.json",manifest)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=Path("build/selector"))
    args = p.parse_args()
    t = process_time()
    collect(args.out)
    print("CPU",process_time()-t)
