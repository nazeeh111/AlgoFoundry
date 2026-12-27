"""Literal tick matrices and independent comparison tests for the sensitivity census.

Each row of a branch matrix is one legal action, with a byte per
task. Columns whose values never vary can be elided after inspection.
The reference implementation uses shifted integer events instead.
"""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from math import comb
import runpy
import numpy as np


W = runpy.run_path(str(Path(__file__).with_name("instrument_windows.py")))
require,raw = W["check"],W["raw"]


def tile(rows, choices):
    """Include every legal tick as its own row, with no word packing."""
    count = sum(b-a+1 for _,a,b in choices)
    arr = np.full((count,len(rows)),3,dtype=np.uint8)
    i = 0
    for geometry,lo,hi in choices:
        for j,case in enumerate(rows):
            written = 0
            for a,b,value in case["loss"][geometry]:
                if a<=hi and b>=lo:
                    start,end = max(a,lo)-lo,min(b,hi)-lo+1
                    require(start==written and type(value) is int and value in range(3), "action")
                    arr[i+start:i+end,j] = value
                    written = end
            require(written==hi-lo+1, "tick omission")
        i += hi-lo+1
    require(i==count and np.all(arr<3),"unpriced program")
    return arr


def split_masses(rows, model):
    """Use descriptor ranks and count the thresholds that give a rank."""
    cache = {}
    def matrix(options):
        key = tuple(map(tuple,options))
        if key not in cache:
            a = tile(rows, options)
            cache[key] = Counter(row.tobytes() for row in a)
        return cache[key]
    all_cuts = Counter(matrix(model["fixed"]))
    mids = all_cuts.copy()
    for box in model["boxes"]:
        col = np.array([r["features"][box["feature"]] for r in rows],dtype=np.int64)
        order = np.argsort(col,kind="stable")
        a,b = box["cut"]
        choices = np.arange(a,b+1,dtype=np.int64)
        ranks = np.searchsorted(col[order],choices,side="right")
        mid = ranks[len(ranks)//2]
        low,high = matrix(box["low"]),matrix(box["high"])
        for rank,size in Counter(ranks.tolist()).items():
            for x,n in low.items():
                for y,m in high.items():
                    full = np.frombuffer(y,dtype=np.uint8).copy()
                    keep = order[:rank]
                    full[keep] = np.frombuffer(x,dtype=np.uint8)[keep]
                    word = full.tobytes()
                    all_cuts[word] += n*m*size
                    if rank==mid:
                        mids[word] += n*m
    require(sum(all_cuts.values())==model["all_cuts"] and sum(mids.values())==model["midpoints"],
            "wrong census size")
    return all_cuts,mids


def threshold(delta):
    """Subset sums via grouped binomial polynomials, counting equally favorable ties."""
    n = sum(max(-x,0) for x in delta)
    poly = [1]+[0]*n
    count = Counter(abs(x) for x in delta if x)
    for v,reps in count.items():
        new = [0]*(n+1)
        for j in range(min(reps,n//v)+1):
            mass = comb(reps,j)
            for k in range(n+1-j*v):
                new[j*v+k] += poly[k]*mass
        poly = new
    return Fraction(sum(poly),2**sum(count.values()))


def decisions(groups,word,agents):
    saved,prob = [],[]
    for name,ref in agents.items():
        if name=="learned":
            continue
        for block in groups:
            d = [sum(ref[i]-word[i] for i in layout) for layout in block]
            saved.append(sum(d))
            prob.append(threshold(d))
    return dict(lower=min(saved)>0,passes=min(saved)>0 and max(prob)<Fraction(1,20),
                worst_p=str(max(prob)))


def verify():
    rows,models,losses,_,proof,_ = W["records"]()
    data = W["source"](W["TARGET"],"sensitivity")
    require(data["panel"]==proof["root"], "wrong range audit")
    all_cuts,mids = split_masses(rows, models["models"][-1])
    keys = [r["key"] for r in rows]
    bases = list(range(0,960,3))
    require([k.split("-")[0] for k in keys]==["ray"]*480+["moment"]*480 and
            all([keys[i+j].split("-")[-1] for j in range(3)]==["uniform","unequal","shift"]
                and len({keys[i+j].rsplit("-",1)[0] for j in range(3)})==1 for i in bases),
            "expected instrument order")
    full = [[[i,i+1,i+2] for i in bases[s:s+160]] for s in (0,160)]
    shifted = [[[g[-1]] for g in fam] for fam in full]
    classes = []
    for word,count in all_cuts.items():
        totals = {"ray":sum(word[:480]),"moment":sum(word[480:]),"total":sum(word),
                  "ray-shift":sum(word[2:480:3]),"moment-shift":sum(word[482::3])}
        classes.append(dict(loss=totals,canonical=word==bytes(losses["learned"]),
                            multiplicity=count,midpoints=mids[word],
                            full=decisions(full,word,losses),shifted=decisions(shifted,word,losses),
                            signature=sha256(word).hexdigest()))
    def reorder(items):
        return sorted(items,key=lambda r:r["signature"])
    require(raw(reorder(classes))==raw(reorder(data["classes"])) and
            sum(c["canonical"] and c["midpoints"]>0 for c in classes)==1, "loss-vector mismatch")
    for key,field in (("all_cuts","multiplicity"),("midpoint","midpoints")):
        subset = [c for c in classes if c[field]>0]
        def size(items):
            return [len(items),sum(row[field] for row in items)]
        pairs = {}
        for c in subset:
            k = c["loss"]["ray"],c["loss"]["moment"]
            pairs.setdefault(k,[]).append(c)
        summary = dict(size=size(subset),joint=[[*k,*size(pairs[k])] for k in sorted(pairs)])
        for part in ("full","shifted"):
            tail = lambda c:Fraction(c[part]["worst_p"])
            best = min(map(tail,subset))
            summary[part] = dict(best_worst_p=str(best),
                                 minimizing=size([v for v in subset if tail(v)==best]),
                                 passing=size([v for v in subset if v[part]["passes"]]),
                                 lower=size([v for v in subset if v[part]["lower"]]))
        require(raw(summary)==raw(data[key]),"summary mismatch")
        print(key, summary["size"],summary["full"]["best_worst_p"],summary["shifted"]["best_worst_p"])
    columns = list(zip(*all_cuts,strict=True))
    changed = [keys[i] for i,c in enumerate(columns) if len(set(c))>1]
    print("varying tasks", len(changed), "of", len(columns))
    print(changed)
    print("joint classes, decisions, multiplicities and sign tests agree")


if __name__=="__main__":
    verify()
