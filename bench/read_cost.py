"""Post-study equal-start cost comparison on every expanded field tree.

All methods start from the same prefix objects. The verifier buys
pre-existing values on demand. Direct controls construct the exact
integer numerators, with a separate batched implementation for the
identity-plus-extra form of these four instrument families.
"""
from argparse import ArgumentParser
from copy import copy
from hashlib import sha256
from itertools import product
from pathlib import Path

import numpy as np

from algofoundry.dispatch import lookup
from algofoundry.fields import Field
from algofoundry.positive import activate, caps, menu, run as inspect
from algofoundry.query_order import Plan
from algofoundry.response_solver import real
from algofoundry.rounding import nearest
from algofoundry.signed_fields import SignedField
from algofoundry.train_correction import clock, duration, read, save
from algofoundry.two_attempts import Task, require

ARMS = ("original","refit","fixed","scalar","batch")
PASSES = 3


def stream():
    for key in read("results/fields/run.json")["keys"]:
        r = read("results/fields/cases/"+key+".json")
        yield key,Field.parse(r["spec"]),r["reference"]["bits"]
    for key in read("results/signed/run.json")["keys"]:
        r = read("results/signed/reference/"+key+".json")["proof"]
        yield key,SignedField.parse(r["spec"]),r["bits"]


def order(key,repeat):
    """Rotate the order by two positions after a task-dependent shuffle."""
    priority = sorted(ARMS,key=lambda k:sha256(f"{key}/{k}".encode()).digest())
    shift = 2*repeat
    return priority[shift:]+priority[:shift]


def policies():
    a,b = read("results/proof-game.json")["actions"]
    fixed = read("results/read-order/stage-5.json")["static"]
    models = dict(original=Plan.load(a),refit=Plan.load(b),fixed=Plan.load(fixed))
    for w in models.values():
        for tail in (w.low,w.high):
            mask = 0
            for i in w.prefix+tail:
                activate(mask,i)
                mask |= 1 << i
    return models


def batch_prices(task,paths):
    """Construct all free coordinates from the cached choices, exactly."""
    s = task.opt.spec
    n = len(paths)
    columns = [None]*s.size
    parents = [()]
    steps = task.schedule[1]
    maximum = 0
    for j in range(task.h):
        values = [v for p in parents for v in task.nodes[p].options]
        columns[steps[j].label] = values if len(values)==n else [
            x for x in values for _ in range(n//len(values))]
        maximum = max(maximum,max(map(abs,values)))
        if j+1 < task.h:
            parents = [p+(bit,) for p in parents for bit in (0,1)]
    end = [nearest(z[0],steps[-1].den) for p in parents for z in task.nodes[p].children]
    maximum = max(maximum,max(map(abs,end)))
    columns[steps[-1].label] = end
    # Bound *all* intermediate products and partial sums before casting.
    largest = max(max(map(abs,row)) for row in s.extra)
    ceiling = max(maximum,task.gain*max(map(abs,s.target))+maximum*s.size*largest)
    require(max(largest,task.gain,ceiling*sum(s.weights),max(s.weights))<1 << 63,
            "batch integer range")
    z = np.asarray(columns,dtype=np.int64).T
    values = task.gain*np.asarray(s.target,dtype=np.int64)-z@np.asarray(s.extra,dtype=np.int64)
    left = np.abs(values)@np.asarray(s.weights[:s.rank],dtype=np.int64)
    right = np.abs(z)@np.asarray(s.weights[s.rank:],dtype=np.int64)
    return (left+right).tolist()


def execute(base,paths,actor,models):
    task = copy(base)
    task.log = {}
    task.feedback = {}
    task.lookups = task.submissions = 0
    stamp = clock()
    limit = int(task.gain*task.opt.limit)
    paid = checks = 0
    prices = None
    if actor=="scalar":
        prices = [task.submit(p).cost for p in paths]
        decisions = [v<=limit for v in prices]
    elif actor=="batch":
        prices = batch_prices(task,paths)
        decisions = [v<=limit for v in prices]
    else:
        origin = task.gain*task.opt.real
        bounds = caps(origin,task.gain*task.opt.limit-origin,menu())
        plan = models[actor]
        decisions = []
        for p in paths:
            ok,m,k = inspect(plan,lookup(task,p),bounds)
            if ok is None:
                ok = task.submit(p).success
            decisions.append(ok)
            paid += m
            checks += k
    used = duration(stamp)
    stats = dict(reads=paid,tests=checks,direct=len(paths) if prices else task.submissions)
    return decisions,prices,stats,used


def one(item,models):
    key,s,bits = item
    started = clock()
    problem = Task(real(s)[0],bits)
    paths = list(product((0,1),repeat=problem.h))
    setup = duration(started)
    stamp = clock()
    for p in paths[::2]:
        problem.split(p[:-1])
    expand = duration(stamp)
    require(not problem.log and len(problem.nodes)==len(paths)-1,"incomplete prefix tree")
    verdict = exact = None
    work = {}
    rounds = []
    for repeat in range(PASSES):
        watches = {}
        for name in order(key,repeat):
            signs,prices,stats,cost = execute(problem,paths,name,models)
            if verdict is None:
                verdict = signs
            if exact is None:
                exact = prices
            require(len(signs)==len(paths) and signs==verdict,"verdict "+key)
            require(prices is None or prices==exact,"physical price "+key)
            require(work.setdefault(name,stats)==stats,"unstable billing")
            watches[name] = cost
        rounds.append(watches)
    require(not problem.log and len(problem.nodes)==len(paths)-1,"source state changed")
    digest = sha256(",".join(map(str,exact)).encode()).hexdigest()
    return dict(key=key,n=len(paths),success=sum(verdict),bills=work,digest=digest,
                setup=setup,expansion=expand,rounds=rounds)


def run(out):
    models = policies()
    out.mkdir(exist_ok=True,parents=True)
    for j,item in enumerate(stream(),1):
        dest = out/(item[0]+".json")
        if dest.exists():
            result = read(dest)
            require(result["key"]==item[0] and len(result["rounds"])==PASSES,
                    "invalid prior timing")
        else:
            save(dest,one(item,models))
        if j%24==0:
            print(j,item[0],flush=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    run(**vars(p.parse_args()))
