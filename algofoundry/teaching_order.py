"""Select extra examples to preserve a previously learned decision.

The loss is the number of reads. The learner minimizes total loss on
the source and any examples added to it. Only source observations
enter this calculation. A sample is (measurements, firing supports).
Each eligible addition is available once.
"""
import numpy as np

from .convex import require
from .query_order import charge, conditional, unresolved


def pending(rows):
    """One column for each example, one row per set of purchases."""
    return unresolved([h for _,h in rows], len(rows[0][0]))


def immediate(root, rows, table):
    """Minimum with a comparison immediately after a prescribed read.

    Nonnegative charges can depend on the purchased set. A fixed order
    can be represented by identical suffixes. If the root is constant,
    the two nonempty branches needlessly constrain the optimization, so
    use a direct fixed-suffix recurrence instead.
    """
    d = len(rows[0][0])
    require(0 <= root < d and table.shape == (1 << d, len(rows)), "root or shape")
    require(table.dtype.kind in "iu" and table.min() >= 0, "invalid charge")
    bound = int(table.max()) * len(rows) * d
    require(bound < (1 << 62), "possible overflow")
    totals = table.sum(axis=1, dtype=np.int64)
    require(totals.max() <= totals[0], "initial mass must bound the charge")
    v = np.asarray([x[root] for x, _ in rows], dtype=object)
    if len(set(v)) == 1:
        from .query_order import Plan
        suffix = {len(table)-1: (0, ())}
        for m in range(len(table)-2, 0, -1):
            if m >> root & 1:
                cost, path = min((c, (i, *p)) for i in range(d) if not m >> i & 1
                                 for c, p in [suffix[m | 1 << i]])
                suffix[m] = cost + int(totals[m]), path
        cost, path = suffix[1 << root]
        return cost + int(totals[0]), Plan((root, *path), None, None, (), ())
    # Block every comparison except at the singleton. The recurrence
    # still considers every cutoff gap and both independent suffix orders.
    prefix = [(bound+1, ())] * len(table)
    prefix[1 << root] = int(totals[0]), (root,)
    result, _ = conditional(v, root, table, totals, prefix)
    require(result and result[1].prefix == (root,), "missing root split")
    return result


def capped_gap(source, pool, anchor, root, price=1):
    """A lower bound valid for every subset of the candidate pool.

    For any contender w and k distinct additions the gap against the
    anchor is at least gap - price*k. The maximum discount for each
    optional row is its positive advantage over the anchor beyond
    price. Subtracting it gives min(cost, cap) - cap. This cost stops
    charging after cap reads. Since every order pays at least one,
    raising a smaller cap to one leaves the expression unchanged.
    """
    require(source and type(price) is int and price > 0, "positive price required")
    rows = [*source, *pool]
    n = len(source)
    table = pending(rows)
    anchor_bill = [charge(anchor, x, h) for x,h in rows]
    caps = [max(1, b-price) for b in anchor_bill[n:]]
    depth = np.asarray([m.bit_count() for m in range(len(table))])
    if caps:
        table[:, n:] &= depth[:, None] < np.asarray(caps)
    value, plan = immediate(root, rows, table)
    trial = [charge(plan, x, h) for x,h in rows]
    bonus = [(j, cap-c) for j,(cap,c) in enumerate(zip(caps,trial[n:],strict=True))
             if cap > c]
    gap = value - sum(caps) - sum(anchor_bill[:n])
    require(gap == sum(trial[:n])-sum(anchor_bill[:n])-sum(t for _,t in bonus),
            "capped objective mismatch")
    return dict(gap=gap, price=price, bonus=bonus, anchor=sum(anchor_bill[:n]),
                competitor=sum(trial[:n]), cap_sum=sum(caps), value=value, plan=plan.export())


def old_extreme(root, enlarged, original):
    """Among best orders for the new library, maximize original cost."""
    n = len(original)
    require(n and len(enlarged) == n and all(a == b for (a,_),(b,_) in
            zip(original,enlarged,strict=True)), "different observations")
    d = len(original[0][0])
    scale = d*n+1
    # All paths incur a constant per step, including after stopping.
    # This avoids signed arithmetic in the prefix/suffix recurrence.
    table = pending(enlarged).astype(np.int64)
    table *= scale
    table += 1-pending(original)
    value, plan = immediate(root, enlarged, table)
    now = sum(charge(plan,x,h) for x,h in enlarged)
    old = sum(charge(plan,x,h) for x,h in original)
    require(value == scale*now + n*d-old, "lexicographic objective mismatch")
    return [now, old]


def first_bounds(rows):
    """Clairvoyant lower bounds for each first purchase and delayed tests."""
    d = len(rows[0][0])
    require(d >= 2, "a delayed test requires two readings")
    table = pending(rows)
    bits = np.array([m.bit_count() for m in range(1 << d)],dtype=np.uint8)
    # Propagate the size of the cheapest resolving superset downwards.
    best = np.where(table == 0, bits[:,None], np.uint8(d))
    for i in range(d):
        view = best.reshape((-1, 2, 1 << i, len(rows)))
        np.minimum(view[:,0], view[:,1], out=view[:,0])
    first = [int(best[1 << i].sum()) for i in range(d)]
    def ordered(i,j):
        return int(np.where(table[1 << i], best[(1 << i) | (1 << j)], 1).sum())
    delayed = min(ordered(i,j) for i in range(d) for j in range(d) if i != j)
    return first, delayed


def lower_charge(root, hits, d):
    return min([d]+[(s | (1 << root)).bit_count() for s in hits])


def screening(pool_full, pool_base, target, anchor):
    """Find rows where the old policy is optimal and the rival root
    necessarily costs one extra purchase, even with perfect hindsight."""
    root = target.prefix[0]
    other = anchor.prefix[0]
    out = []
    for j,((x,h),(v,b)) in enumerate(zip(pool_full,pool_base,strict=True)):
        require(x == v, "different pool rows")
        c = charge(target,x,b)
        if (c == lower_charge(root,h,len(x)) and
            c+1 == lower_charge(other,h,len(x)) == charge(anchor,x,h)):
            out.append(j)
    return out


def intervals(groups, full, fixed):
    """An upper library and a mandatory library for each region on
    which the given positive weighted OR expression is constant."""
    # A proof that hits more active terms has priority. Terms already
    # covered cannot affect later choices.
    if not groups:
        yield full, fixed
        return
    used = set().union(*groups)
    require(used and used <= full-fixed, "invalid proof terms")
    i = min(used, key=lambda k: (-sum(w for term,w in groups.items() if k in term),k))
    yes = {s:w for s,w in groups.items() if i not in s}
    no = {}
    for s,w in groups.items():
        t = frozenset(s)-{i}
        if t:
            no[t] = no.get(t,0)+w
    yield from intervals(yes, full, fixed|{i})
    yield from intervals(no, full-{i}, fixed)
