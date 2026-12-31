"""Reconstruct the physical channel definitions independently of the generator."""
from hashlib import sha256
from random import Random

from verification.quiet_game import check, DELTA
from verification.quiet_panel import satisfying, witnesses
from verification.quiet_worlds import collision
from verification.routed_quiet import pack

FAMILIES = ("pulse", "ring", "packet", "tree")
DICTIONARY = {d: j for j, d in enumerate(DELTA)}


def rng(seed, key, slot):
    b = pack(["measurements-1", seed, key, slot])
    return Random(int(sha256(b).hexdigest(), 16))


def measured(family, sequence):
    if family == "pulse":
        impulse = [0]*6
        for x, a in sequence:
            impulse[x] += a
        signal = [0]*10
        for i in range(6):
            for j, factor in enumerate((1, 2, 3, 2, 1)):
                signal[i+j] += factor*impulse[i]
        return signal[4]//3, signal[5]//3
    if family == "ring":
        v = [0]*7
        for x, a in sequence:
            v[x] += a
        for _ in range(2):
            v = [v[i-1]+2*v[i]+v[(i+1) % 7] for i in range(7)]
        return v[0]//4, v[2]//4
    if family == "packet":
        packets = [a for a, m in sequence for _ in range(m)]
        return sum(packets)//5, len(packets)//2
    check(family == "tree", "bad instrument key")
    leaves = [0]*8
    for x, a in sequence:
        leaves[x] += a
    parents = [x+y for x, y in zip(leaves[::2], leaves[1::2], strict=True)]
    return sum(parents)//4, max(parents)//3


def alphabet(seed, key):
    family, n, _ = key
    gen = rng(seed, key, "instrument")
    tags = gen.sample(list(range(1, n)), k=3)

    def draw():
        if family == "pulse":
            return gen.randint(0, 5), (-3, -2, -1, 1, 2, 3)[gen.randrange(6)]
        if family == "ring":
            return gen.randint(0, 6), gen.randrange(1, 5)
        if family == "packet":
            return gen.randrange(1, 13), gen.choice([1, 2, 3])
        return gen.randint(0, 7), gen.randrange(1, 10)

    groups, included, channels = [], [], []
    for tag in tags:
        events = [draw() for _ in range(n)]
        channels.append((tag, events))
        classes = {}
        for mask in range(1, 1 << n):
            if mask.bit_count() <= 3 and mask >> tag & 1:
                reading = measured(family, [event for j, event in enumerate(events) if mask >> j & 1])
                classes.setdefault(reading, []).append(mask)
        proposal = groups + sorted(v for v in classes.values() if len(v) >= 2)
        ok = not collision(dict(enumerate(proposal)), [])
        if ok:
            groups = proposal
        included.append(ok)
    return dict(key=key, groups=groups, enabled=included, channels=channels, silent=0)


def inspect(seed, key, row):
    book = alphabet(seed, key)
    check(row["digest"] == sha256(pack(book)).hexdigest() and row["aliases"] == len(book["groups"])
          and row["enabled"] == book["enabled"] and tuple(row["key"]) == key, "instrument mismatch")
    labels, arrays = witnesses(book)
    hidden = sorted(DICTIONARY[d] for d in arrays)
    rng(seed, key, "order").shuffle(hidden)
    check(hidden == row["ordered"], "priority order")
    hit = satisfying(arrays)
    check(hit.bit_count() == row["solutions"], "incorrect solution count")
    return labels, arrays, hit


def replay_arrays(labels, arrays, vector):
    """Evaluate a full local score on a legal deployed array per comparison.

    Every witness has the mark at site 1. All additional occupied sites
    have private singleton observations. If the left and right causes
    total four events, each additional pair still fits the four-event cap.
    """
    active = {v for row in arrays.values() for v in row if v}
    scores = {}
    for label in active:
        flags = {(cause.bit_count(), cause & 1) for cause in labels[label]}
        scores[label] = sum(vector[2*k-1-bit] for k, bit in flags if k <= 3)
    for row in arrays.values():
        check(all(scores[row[1]] > scores[label] for i, label in enumerate(row)
                  if i != 1 and label), "deployed local score failed")
    return len(arrays)
