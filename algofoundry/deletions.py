"""Exactly refit every one-case deletion of a two-attempt policy.

Each case contributes two nested indicator functions. Query the sum over
each rectangle of each indicator, then subtract the corresponding level.
The same index serves all deletions. Partial logs have an optimistic
interpretation and are explicitly flagged until the optima are settled.
"""
from dataclasses import dataclass
from .grid_min import Grid
from .trace_fit import LIMIT, encode, observe, point


@dataclass(frozen=True, slots=True)
class Fit:
    loss: int
    counts: tuple[int, int, int]
    chosen: tuple[int, int]
    omitted_loss: int | None
    unresolved: tuple[int, int] | None
    external: tuple[int, int] | None


def refits(groups, top=LIMIT, *, target=None, settled=False):
    """Return the full fit followed by the fit excluding each case.

    Supply groups from trace_fit.encode, one per case. The loss and counts
    are optimistic when logs are partial. An unresolved point is a specific
    minimizing weight that still depends on a missing outcome, including an
    omitted outcome. If settled is true, the caller guarantees the groups are
    complete on every relevant weight. The optional independent target must
    be complete and is used only to report the range of transfer losses.
    """
    n = len(groups)
    width = top+1
    whole = (0, top, 0, top)
    rows = [b for g in groups for b in g]
    losses = Grid(width, width, ((*b[:4], b.loss) for b in rows if b.loss))
    status = None
    if not settled:
        status = Grid(width, width, ((*b[:4], b.loss*(n+1)+b.known) for b in rows))
    extra = None
    if target is not None:
        scale = 2*len(target)+1
        base = [(*b[:4], b.loss*scale) for b in rows if b.loss]
        aux = [b for g in target for b in g if b.loss]
        extra = [Grid(width, width, base+[(*b[:4], s*b.loss) for b in aux]) for s in (1, -1)]

    def restrict(bounds):
        v = losses.query(*bounds)
        unresolved = transfer = None
        if status is not None:
            witness = status.query(*bounds)
            q = witness.value-v.value*(n+1)
            if not 0 <= q <= n:
                raise ValueError("invalid resolution field")
            if q < n:
                unresolved = witness.x, witness.y
        if extra is not None:
            low = extra[0].query(*bounds).value-v.value*scale
            high = v.value*scale-extra[1].query(*bounds).value
            if not 0 <= low <= high < scale:
                raise ValueError("invalid external field")
            transfer = low, high
        return v, unresolved, transfer

    baseline, pending, transfer = restrict(whole)
    answer = [Fit(baseline.value, (baseline.count, 0, 0), (baseline.x, baseline.y),
                  None, pending, transfer)]
    for group in groups:
        best = baseline.value
        counts = [baseline.count, 0, 0]
        chosen = baseline.x, baseline.y
        omitted = 0
        missing = pending
        interval = transfer
        for b in group:
            if b.loss == 0:
                continue
            # First failure has known=0. A second failure has known=1.
            k = 1+b.known
            v, wait, test = restrict(b[:4])
            cost = v.value-k
            if cost > best:
                continue
            if cost < best:
                best = cost
                counts = [0, 0, 0]
                chosen = v.x, v.y
                omitted = k
                missing = wait
                interval = test
            else:
                if (v.x, v.y) < chosen:
                    chosen = v.x, v.y
                    omitted = k
                if missing is None:
                    missing = wait
                if test is not None:
                    interval = min(interval[0], test[0]), max(interval[1], test[1])
            counts[k] += v.count
        answer.append(Fit(best, tuple(counts), chosen, omitted, missing, interval))
    return answer


def resolve(books, query, top=LIMIT):
    """Close all single-deletion ties, usually after the full fit is known."""
    history = []
    groups = [encode(b.values(), top) for b in books]
    while True:
        results = refits(groups, top)
        missing = sorted({v.unresolved for v in results if v.unresolved is not None})
        stats = dict(witnesses=missing, requested=0, fresh=0)
        history.append(stats)
        if not missing:
            return results, history
        for x, y in missing:
            for i, group in enumerate(groups):
                if point(group, x, y)[1]:
                    continue
                stats["requested"] += 1
                groups[i], count = observe(books[i], query(i,x,y), x, y, top)
                stats["fresh"] += count
        if not stats["fresh"]:
            raise ValueError("deletion log failed to grow")
