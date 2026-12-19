"""AF3 training sources. One output, one input, one spatial dimension."""
import random
from .matrix import Matrix

NAMES = ["dense","sparse","echo"]


def draw(rng, family):
    k = rng.randint(11,24)
    if family == "dense":
        taps = rng.sample(range(rng.randint(k+4, 3*k)), k)
    elif family == "sparse":
        span = rng.randint(k*k//2, k*k*k//6)
        taps = rng.sample(range(span), k)
    elif family == "echo":
        # Delay-and-add data with jitter and missing taps, no matrix encoding.
        span = rng.randint(8, 60)
        anchor = rng.sample(range(span), rng.randint(4, min(8,span)))
        taps = set()
        for b in rng.sample(range(10*span),rng.randint(2,5)):
            taps.update(b+a for a in anchor if rng.random()<.8)
        taps.update(rng.sample(range(10*span),rng.randint(1,4)))
    else:
        raise ValueError(family)
    return tuple(sorted(x-min(taps) for x in taps))


def key(t):
    taps = tuple(e[2] for e in t.edges)
    return min(taps,tuple(taps[-1]-x for x in reversed(taps)))


def source(family, n, seed, exclude=()):
    rng = random.Random(seed)
    seen = {key(t) for t in exclude}
    tasks = []
    while len(tasks)<n:
        taps = draw(rng, family)
        if not 9<=len(taps)<=32:
            continue
        t = Matrix(f"{family}-{seed}-{len(tasks)}",1,1,tuple((0,0,x,0,0) for x in taps))
        if key(t) not in seen:
            seen.add(key(t))
            tasks.append(t)
    return tasks
