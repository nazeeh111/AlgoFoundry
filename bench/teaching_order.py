"""Compute a sharp teaching set using only the two source logs."""
from argparse import ArgumentParser
from math import comb
from pathlib import Path

from algofoundry.convex import require
from algofoundry.proof_map import compile_map, contrasts, resolve
from algofoundry.query_order import charge
from algofoundry.readout import supports
from algofoundry.teaching_order import (capped_gap, first_bounds, immediate, intervals,
    lower_charge, old_extreme, pending, screening)
from algofoundry.train_correction import clock, duration, read, save
from .proof_map import records


def select(history, pool, masks, base, bank, original, switched):
    """Produce a repair and certify its cardinality or report a gap.

    Screen every supplementary row. This counts selected examples,
    not the work of finding them. No candidate is given extra weight.
    """
    full = frozenset(range(len(masks)))
    root, rival = original.prefix[0], switched.prefix[0]
    require(root != rival, "nothing to separate")

    def dataset(keys, allowed=full):
        return [(bank[k][0], tuple(sorted({masks[i] for i in bank[k][1] if i in allowed})))
                for k in keys]

    def total(w, rows):
        return sum(charge(w,x,h) for x,h in rows)

    src, old = dataset(history), dataset(history, base)
    extra, weaker = dataset(pool), dataset(pool, base)
    first, delayed = first_bounds(src)
    # Positive excess beyond one read identifies a possible special
    # example. Independently optimize again without it to test necessity.
    lower = capped_gap(src,extra,switched,root)
    size = lower["gap"]+1
    selected = [j for j,_ in lower["bonus"]]
    require(len(selected) == 1 and size > 1, "no single exceptional witness")
    excluded = capped_gap(src, [v for j,v in enumerate(extra) if j not in selected], switched,root)
    special = [pool[j] for j in selected]
    add = dataset(special)
    lo = sum(lower_charge(root,h,len(x)) for x,h in add)
    require(lo == total(original,dataset(special,base)), "witness is not tight")
    ordinary = [pool[j] for j in screening(extra,weaker,original,switched) if j not in selected]
    take = size - len(special)
    require(len(ordinary) >= take, "insufficient witnesses")

    # The delayed comparison bound is valid on history alone. Bound
    # the anchor at every possible choice of up to 'size' extra rows.
    top = sorted((charge(switched,x,h) for x,h in extra),reverse=True)
    maximum = lower["anchor"]+sum(top[:size])
    require(maximum < delayed, "cannot exclude delayed competitors")
    # For the constructive direction, all other initial reads must
    # be excluded on any of our proposed sets.
    a0 = total(original,old)
    ordinary_price = sorted((charge(original,x,h) for x,h in dataset(ordinary,base)),reverse=True)
    budget = a0 + lo + sum(ordinary_price[:take])
    require(budget < delayed, "delayed competitor may fit")
    rivals = {}
    for i,bound in enumerate(first):
        if i not in {root,rival} and bound <= budget:
            cost,_ = immediate(i, src, pending(src))
            rivals[str(i)] = cost
            require(cost > budget, "other root may fit")

    x, ids = zip(*(bank[k] for k in history))
    _,terms = contrasts(original,x,masks,list(map(frozenset,ids)),base,full)
    checks = []
    for high, low in intervals(terms, full, base):
        rows = dataset(history,high)
        best, worst = old_extreme(root,rows,old)
        upper = total(original,dataset(history,low))
        require(best == upper and worst == a0, "old optimality under transfer is unproved")
        combined = rows+dataset(special,high)
        other,_ = immediate(rival,combined,pending(combined))
        margin = other - (upper+lo) + take
        require(margin > 0, "possible surviving rival")
        checks.append(dict(absent=sorted(full-high), required=sorted(low-base),
                           best=best, original_max=worst,
                           rival_with_special=other, margin=margin))

    # A concrete deterministic teaching set. All subsets of this size
    # in the screened group satisfy the same inequalities.
    teaching = special + ordinary[:take]
    out = dict(original=original.export(),switched=switched.export(),
        root=root, rival=rival, size=size, special=special, screened=ordinary,
        certified_sets=comb(len(ordinary),take), selected=teaching, lower=lower,
        excluded=excluded, necessary=excluded["gap"] >= size, first=first,
        delayed=delayed, rival_cap=maximum, old_cap=budget, other=rivals,
        witness_cost=lo, corners=checks)
    return out, teaching


def run(out, timing):
    tick = clock()
    bank = records()
    data = read("results/program-map.json")
    sample = data["samples"]["history"]
    masks = [supports(v) for v in data["rules"]]
    base = frozenset(sample["base"])
    original = resolve(sample,[])[1]
    switched = resolve(sample,range(len(masks)))[1]
    history = [tuple(k) for batch in read("results/unpriced-sequence.json") for k in batch]
    balanced = read("results/unpriced/balanced.json")["inputs"]
    pool = sorted(set(map(tuple,balanced))-set(history))
    require(len(history) == len(set(history)) and set(bank) == set(history)|set(pool),
            "wrong candidate universe")
    times = dict(prepare=duration(tick))
    tick = clock()
    proof, selected = select(history,pool,masks,base,bank,original,switched)
    times["selection"] = duration(tick)
    print("selected",proof["size"],"special",proof["special"],"screened",len(proof["screened"]),
          "necessary",proof["necessary"],"time",times,flush=True)

    # Fit the actual augmented log, without supplying the old program
    # or restricting the prefix or measurement set of the learner.
    tick = clock()
    values,observed = zip(*(bank[k] for k in history+selected))
    response = compile_map(values,observed,masks,base)
    times["retrain"] = duration(tick)
    print("retrained",len(response["solves"]),"fits",times["retrain"],flush=True)
    save(out,dict(history=len(history),pool=len(pool),certificate=proof,retrained=response))
    save(timing,times)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--timing",required=True,type=Path)
    run(**vars(p.parse_args()))
