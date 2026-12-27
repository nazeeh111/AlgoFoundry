"""Loss over all tied, fully observed training optima, including cut positions.

Training rows supply a list of constant loss intervals per action
geometry. The target may have a different set of boundaries. No target
is needed to construct the source boxes. Within each box, changing a
cut transfers whole groups and changes each side's cost function by
range additions. All counts below are exact integers.
"""
from bisect import bisect_left
import numpy as np
from .center_fit import SENSORS
from .centering import CHARTS
from .two_attempts import require


def expand(series,unit):
    """Rows of per-task losses and the corresponding constant tick slabs."""
    mats = []
    segments = []
    for g in range(2):
        ends = sorted({e for row in series for e,z in row[g]})
        require(ends and 0<=ends[0] and ends[-1]==2*unit,"tick endpoints")
        mat = np.empty((len(series),len(ends)),dtype=np.int8)
        pos = {x:i for i,x in enumerate(ends,1)}
        for i,p in enumerate(series):
            j = 0
            for hi,value in p[g]:
                new = pos[hi]
                require(j<new and 0<=value<=2,"invalid cost")
                mat[i,j:new] = value
                j = new
            require(j==len(ends),"incomplete function")
        mats.append(mat)
        for a,b in zip([0]+[v+1 for v in ends[:-1]],ends,strict=True):
            segments.append([g,a,b])
    return np.concatenate(mats,axis=1),segments


def intervals(costs,segments):
    best = costs.min()
    result = []
    for index in np.flatnonzero(costs==best):
        g,a,b = segments[index]
        if result and result[-1][0]==g and result[-1][2]+1==a:
            result[-1][2] = b
        else:
            result.append([g,a,b])
    return result


def width(actions):
    return sum(b-a+1 for g,a,b in actions)


def optimal(features,series,unit):
    """All two-sided splits, including the case of a fixed-policy tie.

    Equivalent actions with different ticks are separate policies.
    Constant policies and split policies have separate encodings.
    Exclude empty training sides, in accordance with the declared class.
    """
    n = len(features)
    require(1<=n<10**7 and len(series)==n,"inputs")
    M,segments = expand(series,unit)
    total = M.sum(0,dtype=np.int32)
    constant = intervals(total,segments)
    constant_loss = best = int(total.min())
    winners = []
    for feature in SENSORS:
        order = sorted(range(n),key=lambda i:features[i][feature])
        left = np.zeros_like(total)
        for j,i in enumerate(order[:-1]):
            left += M[i]
            a,b = features[i][feature],features[order[j+1]][feature]
            if a==b:
                continue
            right = total-left
            price = int(left.min()+right.min())
            if price<best:
                winners = []
                best = price
            if price==best:
                winners.append(dict(feature=feature,cut=[a,b-1],size=j+1,
                                    low=intervals(left,segments),high=intervals(right,segments)))
    fixed = constant if best==constant_loss else []
    pairs = sum(width(w["low"])*width(w["high"]) for w in winners)
    count = sum(width(w["low"])*width(w["high"])*(w["cut"][1]-w["cut"][0]+1)
                for w in winners)
    return dict(n=n,unit=unit,loss=best,boxes=winners,fixed=fixed,midpoints=pairs+width(fixed),
                all_cuts=count+width(fixed),best_fixed=constant,fixed_loss=constant_loss)


def windows(models):
    """Union of all needed target ticks, including the optimal constants."""
    groups = [[],[]]
    for r in models:
        spans = [r["best_fixed"]]+[q[side] for q in r["boxes"] for side in ("low","high")]
        for actions in spans:
            for g,a,b in actions:
                groups[g].append((a,b))
    result = []
    for g,spans in enumerate(groups):
        parts = []
        for a,b in sorted(spans):
            if parts and a<=parts[-1][1]+1:
                parts[-1][1] = max(parts[-1][1],b)
            else:
                parts.append([a,b])
        result.append(parts)
    return result


class Transfer:
    """Target matrix at the common refinement of queried intervals."""
    def __init__(self,records):
        self.features = [r["features"] for r in records]
        self.starts = []
        matrices = []
        for g in range(2):
            breaks = sorted({x for d in records for a,b,y in d["loss"][g] for x in (a,b+1)})
            table = np.zeros((len(records),len(breaks)),dtype=np.int8)
            for i,row in enumerate(records):
                for a,b,y in row["loss"][g]:
                    table[i,bisect_left(breaks,a):bisect_left(breaks,b+1)] = y
            self.starts.append(breaks)
            matrices.append(table)
        self.matrices = matrices

    def action(self,active,options):
        parts = []
        for g,lo,hi in options:
            ticks = self.starts[g]
            # Include a possible partial slab crossing the left endpoint.
            start = bisect_left(ticks,lo+1)-1
            stop = bisect_left(ticks,hi+1)
            require(0<=start<stop,"action missing from target")
            sums = self.matrices[g][active,start:stop].sum(0)
            for j in (int(sums.argmin()),int(sums.argmax())):
                parts.append((int(sums[j]),CHARTS[g],max(lo,ticks[start+j])))
        return min(parts),max(parts)

    def evaluate(self,model,fixed=False):
        def record(v):
            return dict(feature=None,threshold=None,low=list(v[1:]),high=list(v[1:]),
                        unit=model["unit"])
        ends = [None,None]
        def add(which,loss,w):
            if ends[which] is None or ((loss>ends[which]["cost"]) if which else
                                       (loss<ends[which]["cost"])):
                ends[which] = dict(cost=loss,weights=w)
        if fixed or model["fixed"]:
            ids = list(range(len(self.features)))
            for idx,test in enumerate(self.action(ids,model["best_fixed"])):
                add(idx,test[0],record(test))
        if not fixed:
            for rule in model["boxes"]:
                name = rule["feature"]
                x = [r[name] for r in self.features]
                a,b = rule["cut"]
                cuts = sorted({a}|{v for v in x if a<v<=b})
                for threshold in cuts:
                    l = self.action([i for i,k in enumerate(x) if k<=threshold],rule["low"])
                    r = self.action([i for i,k in enumerate(x) if k>threshold],rule["high"])
                    for i,(low,high) in enumerate(zip(l,r,strict=True)):
                        add(i,low[0]+high[0],dict(feature=name,threshold=threshold,
                            unit=model["unit"],low=list(low[1:]),high=list(high[1:])))
        return dict(minimum=ends[0],maximum=ends[1])
