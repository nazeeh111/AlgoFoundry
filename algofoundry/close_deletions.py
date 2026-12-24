"""Stop pricing a weight as soon as it cannot win its unresolved deletions."""
from .deletions import refits
from .trace_fit import LIMIT, encode, minimum, observe, point


def close(books, query, top=LIMIT):
    """Require a complete certificate for the full optimum on entry.

    Each deletion gets an upper bound from the original canonical optimum.
    At a proposed weight an unresolved deletion can be abandoned once the
    lower bound on retained failures strictly exceeds that upper bound.
    """
    groups = [encode(book.values(),top) for book in books]
    base = minimum((r for group in groups for r in group),top)
    if base.least!=len(groups):
        raise ValueError("settle the full optimum first")
    ceiling = [base.loss-point(group,base.x,base.y)[0] for group in groups]
    log = []

    def priority(i):
        v = books[i]
        failures = sum(not row.success for row in v.values())
        return -failures,len(v)-failures,-len(next(iter(v)))

    while True:
        result = refits(groups,top)
        offers = {}
        for j,entry in enumerate(result[1:]):
            if entry.unresolved is not None:
                offers.setdefault(entry.unresolved,[]).append(j)
        stats = dict(witnesses=sorted(offers),requested=0,fresh=0,abandoned=0)
        log.append(stats)
        if not offers:
            return result,log
        for x,y in stats["witnesses"]:
            candidates = offers[x,y]
            score,known = map(list,zip(*(point(g,x,y) for g in groups)))
            lower = sum(score)
            # If an omitted trial is still unknown, subtract at most two
            # failures. A tighter bound subtracts its current optimistic
            # loss, since all already known failures on it are excluded.
            limit = max(ceiling[i]+score[i] for i in candidates)
            order = [i for i,v in enumerate(known) if not v]
            for i in sorted(order,key=priority):
                if lower>limit:
                    stats["abandoned"] += 1
                    break
                stats["requested"] += 1
                # A failure on the omitted task itself may increase the
                # admissible total by as much. Always finish that task.
                cap = 2 if i in candidates else limit-lower+score[i]
                groups[i],count = observe(books[i],query(i,x,y),x,y,top,cap)
                stats["fresh"] += count
                cost,known[i] = point(groups[i],x,y)
                lower += cost-score[i]
                score[i] = cost
                if i in candidates:
                    limit = max(limit,ceiling[i]+cost)
        if not stats["fresh"]:
            raise ValueError("no progress on an unresolved deletion")
