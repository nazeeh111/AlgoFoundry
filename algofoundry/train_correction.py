"""Train the two-attempt filter search from partial experimental histories."""
import argparse
from math import gcd
from dataclasses import asdict
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
from time import process_time, perf_counter

import numpy as np

from .deletions import resolve
from .prediction import Prediction
from .response_solver import real
from .round_space import Request, exchange
from .scan_search import read, save
from .trace_fit import learn
from .two_attempts import (BRANCH, PRIORITY, TOTAL, UNITS, START, EXPLORE, Policy,
                           Task, Segment, interpolate, require)

STAGES = (("derivative",),("block","forecast"),("change","missing"),("cycle",),("surface",))
COUNTS = (189,60,210,90,90)
VARIANTS = ("continuous","binary","mixed","blind","reverse","fixed")


def stage(family):
    return next(j for j,names in enumerate(STAGES) if family in names)


def identity(spec):
    """Normalize equivalent uniform noise, common scales and rational tolerance."""
    data = spec.copy()
    w = data["noise"]
    data["noise"] = [z//gcd(*w) for z in w] if len(set(w))>1 else []
    data["tolerance"] = str(Fraction(data["tolerance"]))
    return json.dumps(data,sort_keys=True,separators=(",",":"))


def strip(root):
    """Keep the specification and reference precision. Discard all outcomes."""
    rows = []
    for d in ("marginal-source","marginal-panel"):
        for f in sorted((root/d).glob("*-*.json")):
            item = read(f)
            bits = item["bits"] if d=="marginal-source" else item["reference"]["proof"]["bits"]
            rows.append(dict(key=f.stem,spec=item["spec"],bits=bits))
    rows.sort(key=lambda r:(stage(r["spec"]["family"]),r["key"]))
    kept,omitted = {},[]
    for r in rows:
        key = identity(r["spec"])
        if key in kept:
            prior = kept[key]
            require(prior["bits"]==r["bits"],"conflicting depths for identical tasks")
            omitted.append((r["key"],prior["key"]))
        else:
            kept[key]=r
    require(omitted==[("0-052","0-012"),("1-056","1-032"),("2-048","1-004")],
            "changed input multiplicities")
    return list(kept.values())


def split(rows):
    require(len({r["key"] for r in rows})==sum(COUNTS)==len(rows),"case keys")
    require(len({identity(r["spec"]) for r in rows})==len(rows),"duplicate specification")
    groups = [[] for _ in STAGES]
    for row in rows:
        require(set(row)=={"key","spec","bits"},"additional training input")
        groups[stage(row["spec"]["family"])].append(row)
    require(tuple(map(len,groups))==COUNTS,"training composition")
    return groups


def prepare(row):
    if stage(row["spec"]["family"])<3:
        return Task(exchange(Request.parse(row["spec"])),row["bits"])
    return Task(real(Prediction.parse(row["spec"]))[0],row["bits"])


def scalar(attempt, variant):
    if variant=="binary":
        return float(not attempt.success)
    cost = attempt.loss
    u = float(Fraction(cost.numerator,cost.numerator+cost.denominator))
    return float(not attempt.success)+.5*u if variant=="mixed" else u


def train_logit(examples,dim,penalty,reverse=False):
    """Fit on observed pair differences. Encode a unit L1 direction."""
    if not examples:
        return (0,)*dim
    rows, labels = zip(*examples)
    x = np.asarray(rows,dtype=np.float64)/UNITS
    y = np.asarray(labels,dtype=np.float64)
    if reverse:
        y = -y
    mass = abs(y)
    w = np.zeros(dim)
    for _ in range(15):
        prob = 1/(1+np.exp(np.clip(-(x@w),-60.,60.)))
        grad = x.T@(mass*(prob-(y>0)))+penalty*w
        hess = (x.T*(prob*(1-prob)*mass))@x+penalty*np.eye(dim)
        w -= np.linalg.solve(hess,grad)
    require(np.all(np.isfinite(w)), "invalid fit")
    return tuple(np.rint(w*(TOTAL/max(1.e-9,abs(w).sum()))).astype(np.int64).tolist())


def propose(tasks,variant,penalty=1.):
    """A branch compares observed child prices. A repair compares first divergences."""
    require(variant in VARIANTS and penalty>0, "unknown training variant")
    a,b = [],[]
    for task in tasks:
        minima = {}
        samples = sorted(task.log)
        for path in samples:
            price = scalar(task.log[path],variant)
            for k,c in enumerate(path):
                pair = minima.setdefault(path[:k],[None,None])
                if pair[c] is None or price<pair[c]:
                    pair[c] = price
        for prefix,(left,right) in minima.items():
            if left is not None and right is not None and left!=right:
                a.append((task.split(prefix).features,left-right))
        for path in samples:
            if task.log[path].success:
                continue
            rank = task.rank_rows(path)
            found = [(k,minima[path[:k]][1-c]) for k,c in enumerate(path)
                     if minima[path[:k]][1-c] is not None]
            for j,(k,u) in enumerate(found):
                for previous,v in found[:j]:
                    if u!=v:
                        delta = tuple(x-y for x,y in zip(rank[k],rank[previous],strict=True))
                        if variant=="blind":
                            delta = delta[:-4]+(0,)*4
                        b.append((delta,(v-u)/(len(found)-1)))
    w = train_logit(a,len(BRANCH),penalty,variant=="reverse")
    r = train_logit(b,len(PRIORITY),penalty,variant=="reverse")
    return Policy(w,r,TOTAL).reduce(), dict(branch=len(a),priority=len(b))


def summary(tasks):
    return dict(nodes=sum(len(t.nodes) for t in tasks),
                submissions=sum(t.submissions for t in tasks),
                measured=sum(len(t.log) for t in tasks),
                successes=sum(o.success for t in tasks for o in t.log.values()),
                feedback=sum(len(t.feedback) for t in tasks),
                lookups=sum(t.lookups for t in tasks))


def digest_model(policy):
    return sha256(json.dumps(policy.export(),sort_keys=True,separators=(",",":")).encode()).hexdigest()


def fit(tasks,old,new,capped=True,close=False):
    """All log entries are shared across updates. No unobserved outcomes are loaded."""
    segment = Segment(old,new)
    prior = [{p:segment.record(task,p) for p in task.log} for task in tasks]
    def play(i,x,y):
        return segment.play(tasks[i],x,y)
    result, history = learn(prior,play,capped=capped)
    model = interpolate(old,new,result.x,result.y)
    details = dict(certificate=result._asdict(),batches=history,chosen=model.export())
    if close:
        deletions, added = resolve(prior,play)
        require(deletions[0].chosen==(result.x,result.y) and
                sum(deletions[0].counts)==result.count,"different deletion fit")
        details.update(deletions=[asdict(v) for v in deletions],extra=added)
    return model,details


def witness(t,old):
    return [dict(path="".join(map(str,row.path)),coords=row.coords,cost=row.cost)
            for row in list(t.log.values())[old:]]


def update(names,tasks,prior,challenger,close=False,capped=True):
    before = [len(t.log) for t in tasks]
    chosen,details = fit(tasks,prior,challenger,capped=capped,close=close)
    details["new"] = {k:witness(t,j) for k,t,j in zip(names,tasks,before,strict=True) if len(t.log)>j}
    details["measure"] = summary(tasks)
    details["proposed"] = challenger.export()
    details["prior"] = digest_model(prior)
    details["changed"] = chosen!=prior
    return chosen,details


def clock():
    return process_time(),perf_counter()


def duration(start):
    cpu,wall = clock()
    return dict(cpu=cpu-start[0],wall=wall-start[1])


def run(inputs,out,variant="continuous",timing=None,order=(0,1,2,3,4)):
    groups = split(read(inputs))
    require(variant in VARIANTS and len(set(order))==len(order) and all(i in range(5) for i in order),
            "invalid protocol")
    out.mkdir(parents=True,exist_ok=False)
    if timing:
        timing.mkdir(parents=True,exist_ok=False)
    a = clock()
    inputs_hash = sha256(inputs.read_bytes()).hexdigest()
    save(out/"run.json",dict(variant=variant,order=order,source=inputs_hash,branch=BRANCH,
         priority=PRIORITY,initial=START.export(),probe=EXPLORE.export()))
    tasks,names = [],[]
    model = START
    for j,index in enumerate(order,1):
        started = clock()
        for row in groups[index]:
            tasks.append(prepare(row))
            names.append(row["key"])
        elapsed = dict(prepare=duration(started))
        logs = []
        for turn in range(3):
            tick = clock()
            if turn==0 or variant=="fixed":
                endpoint,examples = EXPLORE,None
            else:
                endpoint,examples = propose(tasks,variant)
            after = duration(tick)
            model,record = update(names,tasks,model,endpoint)
            record["examples"] = examples
            logs.append(record)
            elapsed[f"update{turn}"] = dict(propose=after,overall=duration(tick))
        path = f"stage-{j}.json"
        save(out/path,dict(families=STAGES[index],count=len(tasks),updates=logs))
        save(out/f"checkpoint-{j}.json",model.export())
        if timing:
            save(timing/path,elapsed)
        print(variant,j,len(tasks),summary(tasks)["measured"],logs[-1]["certificate"]["loss"],
              sum(int(row["changed"]) for row in logs),digest_model(model)[:12],flush=True)
    if timing:
        save(timing/"total.json",duration(a))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--strip",type=Path,help="write redacted inputs and stop")
    p.add_argument("--root",type=Path,default=Path("results"))
    p.add_argument("--inputs",type=Path,default=Path("results/correction-inputs.json"))
    p.add_argument("--variant",choices=VARIANTS,default="continuous")
    p.add_argument("--order",type=int,nargs="+",default=list(range(5)))
    p.add_argument("--out",type=Path)
    p.add_argument("--timing",type=Path)
    args=p.parse_args()
    if args.strip:
        rows=strip(args.root)
        split(rows)
        save(args.strip,rows)
    else:
        if args.out is None:
            p.error("--out required for training")
        run(args.inputs,args.out,args.variant,args.timing,args.order)


if __name__=="__main__":
    main()
