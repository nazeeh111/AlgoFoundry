"""Two-trial controls for a measurement model at a supplied bit depth.

No method receives the reference numerator, a proof tree, another
method's observations or a cache of instrument outcomes. Every submission
is counted, including duplicates. Unused budget cannot be carried forward.
"""
from hashlib import sha256
from math import sqrt
from pathlib import Path
import numpy as np

from algofoundry.influence import fresh
from algofoundry.marginal import Rule
from algofoundry.marginal_controls import Priority
from algofoundry.predict import actor
from algofoundry.scan_search import read,save
from algofoundry.train_correction import clock,duration,prepare,scalar
from algofoundry.two_attempts import Policy, START, UNITS, require

FITS=Path("results/correction/fits")
SCHEDULES=("binary","blind","fixed","mixed","reverse","interleaved","reversed-order")
SINGLE=("cycles","surfaces","derivatives")
AXES=("residual","quadratic","distance","inverse","next_phase","damped_floor","damped")
SEARCH=("random","portfolio","beam-next","beam-damped","knn")


def policies():
    def load(mode,step):
        return Policy.load(read(FITS/mode/f"checkpoint-{step}.json"))
    chosen=Policy.load(read("model/correction.json"))
    require(chosen==load("continuous",5)==load("continuous",4),"final checkpoint")
    stage1=load("continuous",1)
    require(stage1==load("continuous",2),"second checkpoint changed")
    result={"initial":START,"stage-1":stage1,"stage-3":load("continuous",3),"trained":chosen}
    result["intervention"]=Policy.load(read("model/intervention.json"))
    for name in SCHEDULES:
        result[name]=load(name,5)
    for name in SINGLE:
        result[name]=load(name,1)
    for name in ("calibrate","retune","combined"):
        result[name]=Policy.load(read(f"results/influence/full/{name}.json")["chosen"])
    result["branch-only"]=Policy(chosen.branch,START.priority)
    result["retry-only"]=Policy(START.branch,chosen.priority)
    for k in AXES:
        result[k]=Policy.axis(k,k)
    return result


def priors():
    ridge=np.asarray(read("results/marginal-controls.json")["weights"]["ridge-0.01"])
    evolved=read("results/marginal-fit/evolve-101.json")["checkpoints"]["288"]
    return dict(uniform=None,marginal=actor(),ridge=Priority("ridge-0.01","feature",ridge),
                evolved=Priority("evolved","mixture",Rule(evolved)))


def make_memory():
    """Reconstruct only the 2,160 actual training submissions without repeats."""
    source=read("results/correction-inputs.json")
    trials={r["key"]:[] for r in source}
    for stage in range(1,6):
        for update in read(FITS/"continuous"/f"stage-{stage}.json")["updates"]:
            for name,items in update["new"].items():
                trials[name].extend(items)
    require(sum(map(len,trials.values()))==2160,"training log")
    result=[]
    for r in source:
        task=prepare(r)
        costs={}
        for entry in trials[r["key"]]:
            path=tuple(map(int,entry["path"]))
            require(path not in task.log,"repeated record")
            v=task.submit(path)
            require((v.cost,list(v.coords))==(entry["cost"],entry["coords"]),"wrong example")
            gap=scalar(v,"continuous")
            for j,c in enumerate(path):
                pair=costs.setdefault(path[:j],[2.,2.])
                pair[c]=min(pair[c],gap)
        for p,(a,b) in sorted(costs.items()):
            if max(a,b)<2 and a!=b:
                result.append([*task.split(p).features,round(UNITS*(a-b))])
    return result


class Neighbors:
    def __init__(self,rows):
        records=np.asarray(rows,dtype=np.int64)
        require(records.ndim==2 and records.shape[1]==20 and len(records)>=5 and
                abs(records).max()<=UNITS,"neighbor matrix")
        self.x,self.y=records[:,:-1],records[:,-1]

    def lookup(self,features):
        sq=np.sum((self.x-features)**2,axis=1)
        rows=sq.argsort(kind="stable")[:5]
        return int(self.y[rows].sum()),int(sq[rows[0]])


def retriever(task,memory,log):
    cache={}
    def choose(path,flip):
        if path not in cache:
            cache[path]=memory.lookup(task.split(path).features)
        return int((cache[path][0]>0)^(flip==len(path)))
    def walk(flip):
        p=()
        for _ in range(task.h):
            p+=(choose(p,flip),)
        return task.submit(p)
    first=walk(None)
    yield first
    if not first.success:
        yield walk(min(range(task.h),key=lambda j:abs(cache[first.path[:j]][0])))
    log["neighbors"]=[["".join(map(str,p)),*v] for p,v in sorted(cache.items())]


def guided(task,method,prior,log):
    """PUCT with 1.4 exploration or one least-confident discrepancy."""
    cache={}
    table={}
    flip=None
    for turn in range(2):
        path=()
        trail=[]
        for j in range(task.h):
            if path not in cache:
                split=task.split(path)
                if prior is None:
                    p=.5
                else:
                    raw=split.raw
                    if prior.kind=="mixture":
                        raw=task.sensors.options(j,task.schedule[1][j],*task.at(path),True)[0]
                    p=float(prior.probability(raw))
                cache[path]=p
                table[path]=([0,0],[0.,0.])
            p=cache[path]
            visits,total=table[path]
            if method=="puct":
                def score(c):
                    if visits[c]==1<<(task.h-j-1):
                        return -1.
                    avg=total[c]/visits[c] if visits[c] else 0.
                    return round(avg+1.4*(p if c else 1-p)*sqrt(1+sum(visits))/(1+visits[c]),12)
                c=int(score(1)>score(0))
            else:
                c=int((p>.5)^(turn==1 and j==flip))
            trail.append((visits,total,c))
            path+=(c,)
        r=task.submit(path)
        yield r
        if r.success:
            break
        if method=="discrepancy":
            flip=min(range(task.h),key=lambda k:abs(cache[path[:k]]-.5))
        else:
            for visits,total,c in trail:
                visits[c]+=1
                total[c]+=1./(1.+float(r.loss))
    log["prior"]=[["".join(map(str,k)),v] for k,v in sorted(cache.items())]


def beam(task,column):
    """Retain the two lowest predicted costs of each depth, in prefix order at ties."""
    paths=[()]
    for j in range(task.h):
        choices=[]
        for p in paths:
            r=task.split(p)
            for c in (0,1):
                choices.append((float(r.costs[c,column]),p+(c,)))
        paths=[p for _,p in sorted(choices)[:2]]
    for p in paths:
        v=task.submit(p)
        yield v
        if v.success:
            return


def baseline(task,name,seed,key):
    if name.startswith("beam-"):
        yield from beam(task,9 if name=="beam-next" else 14)
        return
    if name=="portfolio":
        for k in (9,7):
            v=task.walk(lambda r:int(r.features[k]>0))
            yield v
            if v.success:
                return
        return
    require(name=="random","unknown baseline")
    raw=sha256(f"{seed}/{key}/random".encode()).digest()
    n=1<<task.h
    a=int.from_bytes(raw[:16],"big")%n
    b=int.from_bytes(raw[16:],"big")%(n-1)
    for v in (a,b+int(b>=a)):
        r=task.submit(tuple(map(int,f"{v:0{task.h}b}")))
        yield r
        if r.success:
            return


def extract(t,observations,log):
    require(1<=len(observations)<=2 and t.submissions==len(observations) and
            not any(u.success for u in observations[:-1]) and
            (observations[-1].success or len(observations)==2),"submission budget")
    require(len(t.nodes)<=2*t.h-1,"prefix budget")
    log["prefixes"]=len(t.nodes)
    log["calls"]=t.lookups
    log["distinct"]=len(t.log)
    log["trials"]=[dict(path="".join(map(str,u.path)),coords=u.coords,
                         cost=u.cost,success=u.success) for u in observations]
    return log


class Panel:
    def __init__(self,memory):
        self.fits=policies()
        self.priors=priors()
        self.memory=Neighbors(memory)
        self.names=(list(self.fits)+list(SEARCH)+
                    [k+"-"+v for k in ("puct","discrepancy") for v in self.priors])
        require(len(self.names)==len(set(self.names)),"duplicate agent name")

    def run(self,original,name,seed,key):
        t=fresh([original])[0]
        log={}
        if name in self.fits:
            v=t.propose(self.fits[name])
        elif name=="knn":
            v=retriever(t,self.memory,log)
        elif name in SEARCH:
            v=baseline(t,name,seed,key)
        else:
            method,prior=name.split("-")
            require(method in ("puct","discrepancy"),"unknown method")
            v=guided(t,method,self.priors[prior],log)
        return extract(t,list(v),log)

    def compare(self,task,seed,key):
        outputs={}
        elapsed={}
        for name in sorted(self.names,key=lambda s:sha256(f"{seed}/{key}/{s}".encode()).digest()):
            start=clock()
            outputs[name]=self.run(task,name,seed,key)
            elapsed[name]=duration(start)
        return outputs,elapsed


if __name__=="__main__":
    from argparse import ArgumentParser
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    records=make_memory()
    save(args.out,records)
    print(len(records),"neighborhood examples",len(Panel(records).names),"agents")
