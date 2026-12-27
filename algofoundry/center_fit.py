"""Exact updates of a conditional model for integer filter construction.

Only a selected proposal can ask for a binary outcome. Optimistic
unobserved labels give a lower envelope for every policy at once.
All tie decisions are fixed before the first query and independent
of which outcomes have been revealed.
"""
from bisect import bisect_left
from dataclasses import dataclass
import numpy as np

from .centering import CHARTS, Chart, UNIT, descriptors
from .rounding import frame
from .two_attempts import require

SENSORS = ("mean","largest","smallest","spread")


@dataclass(frozen=True)
class Guide:
    feature:str | None
    threshold:int | None
    low:tuple
    high:tuple
    unit:int = UNIT

    def __post_init__(self):
        require(type(self.unit) is int and self.unit>0, "unit")
        for side in (self.low,self.high):
            require(len(side)==2 and side[0] in CHARTS and type(side[1]) is int and
                    0<=side[1]<=2*self.unit,"invalid action")
        if self.feature is None:
            require(self.threshold is None and self.low==self.high,"fixed policy")
        else:
            require(self.feature in SENSORS and type(self.threshold) is int,"unknown gate")

    def select(self,features):
        if self.feature is None or features[self.feature]<=self.threshold:
            return self.low
        return self.high

    def export(self):
        return dict(feature=self.feature,threshold=self.threshold,unit=self.unit,
                    low=list(self.low),high=list(self.high))

    @classmethod
    def load(cls,doc):
        require(set(doc)=={"feature","threshold","unit","low","high"}, "invalid weights")
        return cls(doc["feature"],doc["threshold"],tuple(doc["low"]),tuple(doc["high"]),doc["unit"])

    def candidates(self,opt,bits):
        """New instrument, without source records or precomputed subtrees."""
        raw = frame(opt)
        kind,tick = self.select(descriptors(raw,1<<bits))
        chart = Chart.build(opt,bits,kind,self.unit,raw)
        return chart.cell(tick,tick)[1]

    def propose(self,opt,bits):
        gain = 1 << bits
        for choice in self.candidates(opt,bits):
            x = opt.spec.construct(choice.coords,gain)
            price = opt.spec.test(x,gain)
            ok = price<=opt.limit*gain
            yield dict(path=choice.path,coords=list(choice.coords),row=list(x),cost=price,success=ok)
            if ok:
                return


def pair(record,action):
    kind,tick = action
    runs = record["ranges"][CHARTS.index(kind)]
    j = bisect_left(runs,tick,key=lambda e:e[0])
    return runs[j][1:]


def objective(record,failed,reverse=False):
    """Optimistic loss. Coalesce adjacent cells with the same value."""
    schedules = []
    for segments in record["ranges"]:
        out = []
        for end,i,j in segments:
            a = int(failed.get(i,reverse)) ^ int(reverse)
            b = int(failed.get(j,reverse)) ^ int(reverse)
            value = a*(1+b)
            if out and out[-1][1]==value:
                out[-1] = (end,value)
            else:
                out.append((end,value))
        schedules.append(out)
    return schedules


def constant(action,unit):
    return Guide(None,None,action,action,unit)


def optimize(rows,curves,styles=(0,1),sensors=SENSORS):
    """Minimize aggregate loss over all cutoffs and both chart parameters.

    Prefer a fixed policy, then the most balanced partition, earlier
    descriptor, earlier gap. On each side prefer a center nearest the
    unshifted centroid, then the incident geometry, then the smaller tick.
    No choice depends on the boundaries of a constant-cost component.
    """
    n = len(rows)
    require(n and len(curves)==n and n<10**7 and styles,"empty or oversized input")
    unit = rows[0]["unit"]
    require(all(r["unit"]==unit for r in rows),"different units")
    values = []
    actions = []
    widths = []
    for style in styles:
        stops = sorted(set(e for item in curves for e,v in item[style]))
        require(stops and stops[-1]==2*unit and stops[0]>=0,"curve domain")
        pos = {e:i+1 for i,e in enumerate(stops)}
        block = np.empty((n,len(stops)),dtype=np.int8)
        for i,series in enumerate(curves):
            start = 0
            for e,v in series[style]:
                end = pos[e]
                require(0<=v<=2 and end>start,"invalid loss curve")
                block[i,start:end] = v
                start = end
            require(start==len(stops),"incomplete curve")
        for a,b in zip([0]+[e+1 for e in stops[:-1]],stops,strict=True):
            tick = min(b,max(a,unit))
            actions.append((CHARTS[style],tick))
            widths.append(b-a+1)
        values.append(block)
    raw = np.concatenate(values,axis=1)
    order = sorted(range(len(actions)),key=lambda i:
                   (abs(actions[i][1]-unit),CHARTS.index(actions[i][0]),actions[i][1]))
    cost = np.ascontiguousarray(raw[:,order])
    points = [actions[i] for i in order]
    sizes = np.asarray([widths[i] for i in order],dtype=np.int64)
    totals = cost.sum(axis=0,dtype=np.int32)
    j = int(totals.argmin())
    best = int(totals[j])
    base = constant(points[j],unit)
    options = [(best,0,0,0,0,base)]
    counts = [dict(feature=None,loss=best,tied_actions=int(sizes[totals==best].sum()))]
    for f,feature in enumerate(sensors):
        x = [r["features"][feature] for r in rows]
        ranks = sorted(range(n),key=x.__getitem__)
        boundaries = [i for i in range(n-1) if x[ranks[i]]<x[ranks[i+1]]]
        if not boundaries:
            continue
        # All trials sharing a feature value go to the same side.
        # Work on compressed columns and short row blocks.
        previous = np.zeros_like(totals)
        winner = None
        for first in range(0,n,64):
            stop = min(n,first+64)
            starts = cost[ranks[first:stop]].cumsum(0,dtype=np.int32)
            starts += previous
            previous = starts[-1].copy()
            a = bisect_left(boundaries,first)
            b = bisect_left(boundaries,stop)
            if a==b:
                continue
            gaps = boundaries[a:b]
            left = starts[np.asarray(gaps)-first]
            right = totals-left
            scores = left.min(1)+right.min(1)
            score = int(scores.min())
            if winner is not None and winner[0]<score:
                continue
            for idx in np.flatnonzero(scores==score):
                split = gaps[idx]+1
                rank = (score,-min(split,n-split),split)
                if winner is not None and winner[:3]<=rank:
                    continue
                lo,hi = int(left[idx].argmin()),int(right[idx].argmin())
                winner = (*rank,points[lo],points[hi])
        score,negative,split,lo,hi = winner
        threshold = (x[ranks[split-1]]+x[ranks[split]])//2
        policy = Guide(feature,threshold,lo,hi,unit)
        options.append((score,1,negative,f,split,policy))
        counts.append(dict(feature=feature,loss=score,split=split))
    chosen = min(options,key=lambda a:a[:-1])
    return chosen[0],chosen[-1],base,counts


def fit(rows,oracle,*,initial=None,styles=(0,1),sensors=SENSORS,inverted=False):
    """Query only unresolved trials of lower-envelope winners.

    'oracle(i,j)' must return a bool specifying whether proposal j failed
    on problem i. A previous label can be supplied in initial. The solver
    never needs the numerical price. A tied incumbent cannot be displaced
    by a later disclosure that leaves its own loss unchanged.
    """
    labels = [{} for r in rows] if initial is None else [dict(x) for x in initial]
    require(len(labels)==len(rows),"missing log")
    history = []
    while True:
        curves = [objective(r,known,inverted) for r,known in zip(rows,labels,strict=True)]
        score,policy,fixed,details = optimize(rows,curves,styles,sensors)
        asks = []
        incurred = 0
        for i,(r,known) in enumerate(zip(rows,labels,strict=True)):
            for index in pair(r,policy.select(r["features"])):
                if index not in known:
                    failed = oracle(i,index)
                    require(type(failed) is bool,"one binary outcome required")
                    known[index] = failed
                    asks.append([i,index,int(failed)])
                if known[index]==inverted:
                    break
                incurred += 1
        require(incurred>=score,"lower envelope exceeded actual loss")
        history.append(dict(weights=policy.export(),floor=score,loss=incurred,asks=asks,
                            alternatives=details))
        if incurred==score:
            return policy,labels,history
        require(asks,"strict improvement without evidence")
