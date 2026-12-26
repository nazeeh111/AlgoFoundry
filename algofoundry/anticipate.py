"""Choose experiments under a provisional completion of a binary log.

This optimizer sees a complete *predicted* label function. Its query plan
is the exact shortest extension for that prediction, including all ties
after every single deletion. A caller can execute it on the real oracle
and replan if the predicted outcomes turn out to be wrong.
"""
from collections import defaultdict
from functools import lru_cache

from .deletions import refits
from .two_attempts import FAILURE
from .ledger import minimum_cover, necessary
from .trace_fit import LIMIT, Trial, encode, value


def design(books, forecast, top=LIMIT, *, order=None):
    """forecast(i,x,y) returns predicted trials at a challenged policy.

    Forecasts must define a fixed completion, consistent with all observed
    labels. Priorities and scores are features fixed before pricing. The
    initial undeleted optimum must already be settled.
    """
    original={(i,p) for i,book in enumerate(books) for p in book}
    seen=[dict(b) for b in books]

    @lru_cache(maxsize=None)
    def regions(i,extra):
        return encode((seen[i][p] for p in sorted(books[i].keys()|extra)),top)

    @lru_cache(maxsize=None)
    def prediction(x,y):
        runs=[tuple(forecast(i,x,y)) for i in range(len(books))]
        for i,seq in enumerate(runs):
            if not seq or len(seq)!=2-int(seq[0].success):
                raise ValueError("wrong number of proposed trials")
            for j,t in enumerate(seq):
                flip=None if not j else max(range(len(t.path)),
                    key=lambda k:value(seq[0].repair[k],y,top))
                if any(c!=int((value(line,x,top)>0)^(k==flip))
                       for k,(c,line) in enumerate(zip(t.path,t.scores))):
                    raise ValueError("incorrect predicted path")
                if seen[i].setdefault(t.path,t)!=t:
                    raise ValueError("inconsistent predicted completion")
        return runs

    cuts,visited,history=[],set(),[]
    proposal=set()
    while True:
        by_task=defaultdict(set)
        for i,p in proposal:
            by_task[i].add(p)
        fits=refits([regions(i,frozenset(by_task[i])) for i in range(len(books))],top)
        if fits[0].unresolved is not None:
            raise ValueError("settle primary fit first")
        challengers=defaultdict(list)
        for i,r in enumerate(fits[1:]):
            if r.unresolved is not None:
                challengers[r.unresolved].append(i)
        history.append(dict(proposal=sorted(proposal),challenges=sorted(challengers),
                            constraints=len(cuts)))
        if not challengers:
            return proposal,history,fits
        for xy in sorted(challengers):
            runs=prediction(*xy)
            for i in challengers[xy]:
                # A partial disclosure of the predicted world gives a lower
                # bound on its true minimum. Equality forces this witness's
                # entire run. Otherwise it must accrue at least one more loss.
                for n,row in necessary(runs,original,proposal,i,fits[i+1].loss):
                    key=n,tuple(sorted(row.items()))
                    if key not in visited:
                        cuts.append((n,row))
                        visited.add(key)
        if len(cuts)==history[-1]["constraints"]:
            raise ValueError("no new constraint")
        proposal=minimum_cover(cuts,order=order)


class PrefixModel:
    """Feature-only forecaster. No terminal filter or terminal evaluator."""
    def __init__(self,depth,observe,segment):
        self.depth=depth
        self.observe=observe
        self.segment=segment
        if any(any(p.priority[len(p.branch):]) for p in (segment.a,segment.b)):
            raise ValueError("priority requires terminal feedback")

    def predict(self,path,success):
        rows=[self.observe(path[:j]) for j in range(self.depth)]
        scores=tuple(self.segment.branch(r) for r in rows)
        ranks=() if success else tuple(
            self.segment.priority(tuple((1-2*c)*v for v in r.features)+(0,)*len(FAILURE))
            for c,r in zip(path,rows,strict=True))
        return Trial(path,scores,success,ranks)

    def run(self,x,y,label):
        flip=None
        for _ in range(2):
            path=()
            for j in range(self.depth):
                d=self.segment.branch(self.observe(path))
                path+=(int((value(d,x,self.segment.top)>0)^(flip==j)),)
            t=self.predict(path,label(path))
            yield t
            if t.success:
                break
            flip=max(range(self.depth),key=lambda j:value(t.repair[j],y,self.segment.top))
