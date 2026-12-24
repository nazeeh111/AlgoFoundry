"""Learn to split one distribution only after testing joint realizability.

This deliberately small, retrospective experiment starts from signal
equations and supplied gains. Its trainer sees no target action strings.
The inference path does not read training data, proofs, or a task name.
"""
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
from time import process_time, monotonic
import argparse
import numpy as np

from .adjacent import chain, tree
from .adjacent_signals import Sensors
from .decision_laws import Margin, SCALE, THRESHOLD, ORIGIN, DIRECTIONS, fit
from .marginal_trial import test
from .prediction import Prediction
from .response_solver import real
from .rounding import frame, nearest
from .scan import check
from .scan_search import read, save


def sensor_inputs(x):
    scaled = np.rint(x*SCALE)
    check(np.isfinite(scaled).all() and scaled.min()>=0 and scaled.max()<2**52 and
          np.max(abs(x-scaled/SCALE))<1.e-10, "invalid sensor precision")
    return scaled.astype(np.int64).tolist()


@dataclass(frozen=True)
class Event:
    case: int
    prefix: str
    remaining: int
    margin: Margin

    def value(self, name):
        if name == "elapsed":
            return len(self.prefix)-1
        check(name == "remaining", "unknown context")
        return self.remaining


def prepare(spec, bits):
    check(type(bits) is int and 0 <= bits <= 80 and 2 <= spec.size <= 12, "problem dimensions")
    opt,_ = real(spec)
    gain = 1 << bits
    schedule = chain(frame(opt),gain)
    return opt,gain,schedule,Sensors.make(opt,gain,schedule)


def trial(context, policy=None, demonstration=None):
    """Either record a single demonstration or propose a filter from one policy."""
    check((policy is None)!=(demonstration is None), "supply either a policy or a trace")
    opt,C,(u,steps),sensors = context
    y = sensors.root
    coords = [None]*len(steps)
    path = []
    observations = []
    for k,step in enumerate(steps[:-1]):
        r = len(steps)-1-k
        x,states,values,children = sensors.options(k,step,u,y,True)
        pair = sensor_inputs(x)
        if policy is None:
            branch = demonstration[k]
            observations.append(Margin.from_inputs(pair,branch))
        else:
            mode = policy["mode"]
            check(mode in ("elapsed","remaining","constant"),"context")
            side = int(mode!="constant" and (k if mode=="elapsed" else r)>policy["cut"])
            # The far action wins strictly above half a unit in the final decimal.
            branch = int(Margin.from_inputs(pair,1).expected(policy["laws"][side])>0)
        path.append(branch)
        coords[step.label] = values[branch]
        u,y = children[branch],states[branch]
    coords[steps[-1].label] = nearest(u[0],steps[-1].den)
    return test(opt,C,coords,path), observations


def teach(context, index):
    """Evaluate legal hypotheses and derive necessary actions when the path is unique."""
    opt,C,schedule,_ = context
    _,costs,leaves = tree(opt,C,schedule)
    hits = [i for i,v in enumerate(costs) if v<=C*opt.limit]
    check(len(hits)==1,"this experiment studies unique successful paths")
    s = opt.spec.size-1
    target = format(hits[0],"0"+str(s)+"b")
    result,obs = trial(context,demonstration=list(map(int,target)))
    check(result["success"] and tuple(result["coords"])==leaves[hits[0]],"training tree order")
    events = [Event(index,target[:i+1],s-i,m) for i,m in enumerate(obs)]
    return events,dict(costs=costs,path=target,result=result)


def pair_proofs(events):
    # A strict common advantage at any finite test point proves compatibility.
    # A finite search failure alone is never counted as a conflict.
    axes = [ORIGIN,*DIRECTIONS]
    for j in range(3):
        for t in range(-6,9):
            a = [0,0,0,1<<max(-t,0)]
            a[j] = 1<<max(t,0)
            axes.append(tuple(a))
    active = [{j for j,z in enumerate(axes) if e.margin.at(z)>0} for e in events]
    proofs = []
    for i,j in combinations(range(len(events)),2):
        if active[i] & active[j]:
            continue
        proof = fit([events[i].margin,events[j].margin])
        if proof["status"]=="conflict":
            proofs.append(dict(indices=[i,j],proof=proof))
    return proofs


def gates(events):
    yield "constant",None,[0]*len(events)
    for kind in ("elapsed","remaining"):
        values = [e.value(kind) for e in events]
        for cut in sorted(set(values))[:-1]:
            yield kind,cut,[int(v>cut) for v in values]


def learn(events):
    """First strictly feasible context in a public language of clocks."""
    proofs = pair_proofs(events)
    attempts = []
    for kind,cut,split in gates(events):
        history = dict(mode=kind,cut=cut)
        attempts.append(history)
        conflict = next((q for q,row in enumerate(proofs)
                         if len({split[i] for i in row["indices"]})==1),None)
        if conflict is not None:
            history["excluded_by"] = conflict
            continue
        fits = []
        for side in range(max(split)+1):
            group = [e.margin for i,e in enumerate(events) if split[i]==side]
            result = fit(group)
            fits.append(result)
            if result["status"]!="fit":
                break
        history["groups"] = fits
        if fits[-1]["status"]=="fit":
            policy = dict(mode=kind,cut=cut,laws=[g["law"] for g in fits])
            return policy,dict(attempts=attempts,conflicts=proofs)
    return None,dict(attempts=attempts,conflicts=proofs)


def run(examples,out,cost=None):
    started = process_time(),monotonic()
    cases = read(examples)
    out.mkdir(exist_ok=True,parents=True)
    contexts,events,steps = [],[],[]
    policy = None
    for i,case in enumerate(cases):
        context = prepare(Prediction.parse(case["spec"]),case["bits"])
        before = trial(context,policy)[0] if policy else None
        contexts.append(context)
        block,evidence = teach(context,i)
        events.extend(block)
        policy,history = learn(events)
        check(policy is not None,"no strict fit in this clock language")
        after = [trial(c,policy)[0] for c in contexts]
        check(all(v["success"] for v in after),"fit did not reproduce training path")
        steps.append(dict(source=case["source"],before=before,experiment=evidence,
                          learning=history,after=after,policy=policy))
        print(i+1,case["source"],len(events),"decisions,",policy["mode"],policy["cut"],
              "before",before and before["success"],"after",[v["cost"] for v in after],flush=True)
    save(out/"stages.json",steps)
    save(out/"rules.json",policy)
    if cost:
        save(cost,dict(cpu=process_time()-started[0],wall=monotonic()-started[1]))


if __name__=="__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--examples",type=Path,default=Path("examples/remaining.json"))
    arg.add_argument("--out",type=Path,required=True)
    arg.add_argument("--cost",type=Path)
    run(**vars(arg.parse_args()))
