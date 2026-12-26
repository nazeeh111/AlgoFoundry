"""Perturb learning at a strict omission, restore the case, fit the new direction.

All proposals are evaluated against the same current model. Each starts
from the incumbent's history, with a fresh private log. Separated caches
avoid charging multiple physical computations to an offline replay.
"""
from .close_deletions import close
from .train_correction import digest_model,fit,witness
from .two_attempts import Segment,require


class Private:
    """Reuse immutable prefix and terminal computations only on explicit request."""
    def __init__(self,base,log=None):
        self.base=base
        self.h=base.h
        self.log={} if log is None else dict(log)
        self.calls=0

    def split(self,p):
        return self.base.split(p)

    def rank_rows(self,p):
        require(p in self.log,"out-of-log feedback")
        return self.base.rank_rows(p)

    def submit(self,p):
        self.calls+=1
        if p not in self.log:
            self.log[p]=self.base.submit(p)
        return self.log[p]

    def walk(self,choose,flip=None):
        path=()
        for j in range(self.h):
            path+=(choose(self.split(path))^int(j==flip),)
        return self.submit(path)

    def fork(self):
        return Private(self.base,self.log)


def restore(rows,entries,tasks):
    """Reconstruct one learner's exact ordered observations from its history."""
    lookup={r["key"]:Private(t) for r,t in zip(rows,tasks,strict=True)}
    for stage in entries:
        for record in stage["updates"]:
            for key,attempts in record["new"].items():
                t=lookup[key]
                for v in attempts:
                    path=tuple(map(int,v["path"]))
                    require(path not in t.log,"duplicate history item")
                    z=t.submit(path)
                    require(z.cost==v["cost"] and list(z.coords)==v["coords"],"replay error")
    return list(lookup.values())


def contacts(original,previous,proposed,certificate):
    """Find cases whose removal defeats the actual selected minimizer."""
    tasks=[t.fork() for t in original]
    limits=[len(t.log) for t in tasks]
    segment=Segment(previous,proposed)
    books=[{p:segment.record(t,p) for p in t.log} for t in tasks]
    def run(i,x,y):
        return segment.play(tasks[i],x,y)
    fitted,rounds=close(books,run)
    base=fitted[0]
    require(base.chosen==(certificate["x"],certificate["y"]) and
            base.loss==certificate["loss"] and sum(base.counts)==certificate["count"],
            "different final optimization")
    scores=[]
    for i,(t,best) in enumerate(zip(tasks,fitted[1:],strict=True)):
        paths=list(run(i,*base.chosen))
        require(all(r.path in books[i] for r in paths),"unchecked training endpoint")
        loss=sum(not z.success for z in paths)
        gap=base.loss-loss-best.loss
        require(0<=gap<=2,"invalid loss displacement")
        scores.append(dict(index=i,gap=gap,loss=loss,moved=base.chosen!=best.chosen,
            first_failed=not paths[0].success,overlap=best.counts[base.loss-best.loss]))
    added={j:witness(t,n) for j,(t,n) in enumerate(zip(tasks,limits,strict=True)) if len(t.log)>n}
    return scores,dict(new=added,rounds=rounds)


def bridge(original,prior,alternative):
    """Optimum of the two-dimensional section, including both whole endpoints."""
    if prior==alternative:
        return dict(same=True,new={},calls=0)
    tasks=[t.fork() for t in original]
    weights,record=fit(tasks,prior,alternative)
    added={j:witness(t,len(b.log)) for j,(b,t) in enumerate(zip(original,tasks,strict=True))
           if len(t.log)>len(b.log)}
    return dict(same=False,direction=digest_model(alternative),new=added,
                calls=sum(t.calls for t in tasks),**record)


def rank(scores,mode,random_order):
    pos={v:j for j,v in enumerate(random_order)}
    require(len(pos)==len(scores) and set(pos)==set(range(len(scores))),"permutation")
    def key(s):
        u=pos[s["index"]]
        if mode=="gap":
            return (-s["gap"],-int(s["moved"]),u)
        if mode=="error":
            return (-s["loss"],u)
        if mode=="random":
            return (u,)
        raise ValueError(mode)
    return [s["index"] for s in sorted(scores,key=key)]


def best(base,options):
    """Keep the incumbent on a tie. Use proposal order to break later ties."""
    return min(enumerate([base,*options]),key=lambda pair:pair[1])[0]-1
