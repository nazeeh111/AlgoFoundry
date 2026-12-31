"""Four joint measurement models. The provisional public fixture has n=4 only."""
from collections import defaultdict
from hashlib import sha256
from itertools import combinations, product
from random import Random

from algofoundry.routed import require
from bench.routed_train import pack

FAMILIES = ("pulse", "ring", "packet", "tree")
SIZES = (6, 8, 10)
DRAWS = 24


def roster():
    return list(product(FAMILIES, SIZES, range(DRAWS)))


def randomizer(seed, key, channel):
    return Random(int.from_bytes(sha256(pack(["measurements-1", seed, key, channel])).digest(),
                                 "big"))


def parameters(seed, key):
    """Assign three independent triggered readouts before checking collisions."""
    family, n, _ = key
    rng = randomizer(seed, key, "instrument")
    tags = rng.sample(range(1, n), 3)
    rows = []
    for tag in tags:
        events = []
        for _ in range(n):
            if family == "pulse":
                events.append((rng.randrange(6), rng.choice((-3, -2, -1, 1, 2, 3))))
            elif family == "ring":
                events.append((rng.randrange(7), rng.randint(1, 4)))
            elif family == "packet":
                events.append((rng.randint(1, 12), rng.randint(1, 3)))
            else:
                require(family == "tree", "unknown sensor")
                events.append((rng.randrange(8), rng.randint(1, 9)))
        rows.append((tag, events))
    return rows


def signature(family, events):
    """Combine per-event responses before quantization. Zero is a tagged reading."""
    def tap(t):
        return max(0, 3-abs(t-2))

    def ring(x):
        return (6, 4, 1, 0, 0, 1, 4)[x % 7]

    if family == "pulse":
        return tuple(sum(a*tap(t-p) for p, a in events)//3 for t in (4, 5))
    if family == "ring":
        return tuple(sum(a*ring(t-p) for p, a in events)//4 for t in (0, 2))
    if family == "packet":
        return sum(a*b for a, b in events)//5, sum(b for _, b in events)//2
    require(family == "tree", "unknown sensor")
    # Root total and largest accumulated load of any sibling leaf pair.
    return sum(a for _, a in events)//4, max(
        sum(a for p, a in events if p//2 == i) for i in range(4))//3


def aliases(family, tag, events):
    bins = defaultdict(list)
    other = [i for i in range(len(events)) if i != tag]
    for size in range(3):
        for extra in combinations(other, size):
            selected = (tag, *extra)
            x = signature(family, [events[i] for i in selected])
            bins[x].append(sum(1 << i for i in selected))
    return sorted(tuple(sorted(g)) for g in bins.values() if len(g) > 1)


def decodable(groups):
    """An ambiguity needs two switched sites and at most one other unequal pair.

    Every unequal pair consumes a trigger on both sides and there are
    only three triggers. Index the possible third site by its two residuals.
    """
    switched = set()
    extra = defaultdict(set)
    for row in groups:
        for a, b in product(row, repeat=2):
            if a & 1 and not b & 1:
                switched.add((a, b))
            if a != b and not (a | b) & 1:
                extra[a & ~b, b & ~a].add(a & b)
    for (a, b), (c, d) in combinations(switched, 2):
        if a & d or b & c:
            continue
        u, v = a | d, b | c
        if u == v or any(not h & (u | v) for h in extra.get((v & ~u, u & ~v), ())):
            return False
    return True


def generate(seed, key):
    groups, enabled = [], []
    channels = parameters(seed, key)
    for tag, events in channels:
        proposed = aliases(key[0], tag, events)
        keep = decodable(groups+proposed)
        enabled.append(keep)
        if keep:
            groups.extend(proposed)
    return dict(key=key, groups=groups, enabled=enabled, channels=channels, silent=0)


def priority(seed, key, comparisons):
    seq = sorted(comparisons)
    randomizer(seed, key, "order").shuffle(seq)
    return seq
