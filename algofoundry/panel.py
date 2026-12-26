"""Compress and audit a finite table of deterministic retry policies.

paths[p][i] lists the labels policy p would attempt on task i if all
attempts failed. Every policy stops at its first success. Observations
are supplied separately as ((task, label), success) pairs. Equal labels
on distinct tasks are different trials. No solver or array package needed.
"""
from argparse import ArgumentParser
from pathlib import Path
import json

from .closure import cover,require


class Panel:
    def __init__(self,paths):
        require(paths and paths[0],"empty panel")
        self.n=len(paths[0])
        self.index={}
        self.code=[]
        self.paths=[]
        for policy in paths:
            require(len(policy)==self.n,"unequal task counts")
            runs=[]
            for i,trace in enumerate(policy):
                require(isinstance(trace,(list,tuple)) and trace,"empty or invalid path")
                run=[]
                for a in trace:
                    require(type(a) in (int,str),"label must be a string or integer")
                    if (i,a) not in self.index:
                        self.index[i,a]=len(self.code)
                        self.code.append((i,a))
                    run.append(self.index[i,a])
                runs.append(tuple(run))
            self.paths.append(tuple(runs))

    def encode(self,observed):
        known={}
        for (i,a),ok in observed:
            require(type(i) is int and type(a) in (int,str) and type(ok) is bool,"invalid record")
            require((i,a) in self.index,"label outside policy table")
            v=self.index[i,a]
            require(v not in known,"repeated observation")
            known[v]=ok
        return known

    def _scan(self,known):
        losses=[]
        unresolved=[]
        for runs in self.paths:
            costs=[]
            missing=False
            for run in runs:
                paid=0
                for v in run:
                    if v not in known:
                        missing=True
                        break
                    if known[v]:
                        break
                    paid+=1
                costs.append(paid)
            losses.append((sum(costs),*costs))
            unresolved.append(missing)
        minima=[]
        fit=[]
        for i in range(self.n+1):
            scores=[d[0]-d[i] if i else d[0] for d in losses]
            minimum=min(scores)
            winners=[p for p,c in enumerate(scores) if c==minimum]
            if any(unresolved[p] for p in winners):
                return None
            minima.append(minimum)
            fit.append(dict(omit=i-1 if i else None,loss=minimum,winners=winners,
                       replay=[losses[p][i] for p in winners] if i else []))
        return fit,minima,losses

    def audit(self,observed):
        result=self._scan(self.encode(observed))
        return None if result is None else result[0]

    def compress(self,observed,*,single=False):
        known=self.encode(observed)
        require(len(known)==len(self.index),"builder needs complete table")
        fit,minima,losses=self._scan(known)
        forced=set()
        for p in sorted({p for f in fit for p in f["winners"]}):
            for i,trace in enumerate(self.paths[p]):
                forced.update(trace[:losses[p][i+1]+1])
        constraints=[]
        load=[0]*self.n
        for p,runs in enumerate(self.paths):
            # Winning at even one fit fixes this policy on every task.
            if any(p in f["winners"] for f in fit):
                continue
            units=[]
            parts={}
            for i,trace in enumerate(runs):
                prefix=set()
                seq=[]
                credited=0
                for v in trace[:losses[p][i+1]]:
                    if v not in forced:
                        prefix.add(v)
                    if prefix:
                        seq.append(frozenset(prefix))
                    else:
                        credited+=1
                units.append(credited)
                if seq:
                    parts[i]=tuple(seq)
            baseline=sum(units)
            for j,m in enumerate(minima):
                b=m+1-baseline+(units[j-1] if j else 0)
                if b>0:
                    included={i:s for i,s in parts.items() if i!=j-1}
                    constraints.append((b,included))
                    for i,s in included.items():
                        load[i]+=len(s)
        selected,details=cover(constraints,single=single)
        retained=[(self.code[v],known[v]) for v in sorted(forced|selected)]
        require(self.audit(retained)==fit,"incorrect compressed audit")
        return dict(retained=retained,mandatory=len(forced),extra=len(selected),
                    depth=max(load),rows=len(constraints),audit=fit,greedy=details)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("panel",type=Path)
    parser.add_argument("--single",action="store_true")
    parser.add_argument("--read",type=Path,help="read a log instead of constructing one")
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    data=json.loads(args.panel.read_bytes())
    panel=Panel(data["paths"])
    if args.read:
        log=json.loads(args.read.read_bytes())
        result=panel.audit(log["retained"])
        require(result is not None,"insufficient evidence")
    else:
        result=panel.compress(data["observations"],single=args.single)
    doc=json.dumps(result,sort_keys=True,separators=(",",":"))
    if args.out:
        with args.out.open("x") as out:
            print(doc,file=out)
    else:
        print(doc)
