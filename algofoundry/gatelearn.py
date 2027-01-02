"""Fit a small program library to counterfactual changes in exact storage.

Each action covers the individual bits it removes, compared to the
optimal affine reference. A covered bit is paid for at most once.
"""
from algofoundry.gatecodec import ZERO, atom, atoms, ensure


def dictionary(rows):
    """Each vote represents one residual bit per lane on a training tile."""
    full = 0
    offsets = []
    for record in rows:
        offsets.append(full)
        full += record[0]-min(record)
    masks = []
    for column in zip(*rows, strict=True):
        mask = 0
        for i, (cost, v) in enumerate(zip(column, rows, strict=True)):
            delta = v[0]-cost
            if delta > 0:
                mask |= ((1 << delta)-1) << offsets[i]
        masks.append(mask)
    return masks, full


def cover(masks, size, improve=False):
    """Greedy submodular maximization, then exact one-entry exchange."""
    selected, seen, log = [0], 0, []
    while len(selected) < size:
        j = max((i for i in range(1, len(masks)) if i not in selected),
                key=lambda i: (masks[i] & ~seen).bit_count())
        selected.append(j)
        seen |= masks[j]
        log.append([len(selected)-1, j, seen.bit_count()])
    while improve:
        best = seen.bit_count()
        change = None
        for slot in range(1, size):
            rest = 0
            for k, j in enumerate(selected):
                if k != slot:
                    rest |= masks[j]
            for i, m in enumerate(masks):
                gain = (rest | m).bit_count()
                if gain > best:
                    best = gain
                    change = slot, i, rest | m
        if change is None:
            break
        slot, i, seen = change
        selected[slot] = i
        log.append([slot, i, best])
    ensure(len(set(selected)) == size, "duplicate entry")
    return selected, log


def combinations(simple, shortlist):
    """Construct two-instruction expressions from previously rewarded parts."""
    keep = sorted(simple[j][1] for j in shortlist if j)
    return [(a, b) for a in keep for b in keep if a <= b]


def basic():
    return [(0, a) for a in atoms()]


def plain():
    """Fixed 32-slot shortlist spanning signs, curvature and kink positions."""
    choices = [ZERO]
    for c in (1, 4, 16, 64, 256):
        choices += [(0, atom(0, s*c)) for s in (1, -1)]
    for k in (5, 9, 13):
        for c in (1, 16, 128):
            choices += [(0, atom(k, s*c)) for s in (1, -1)]
    choices += [(0, atom(1, c)) for c in (1, -1, 16)]
    ensure(len(choices) == 32, "control dimensions")
    return choices
