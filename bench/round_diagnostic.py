"""Revisit already exposed grids to test order sensitivity and a local shortcut."""
from collections import Counter
from pathlib import Path
from time import process_time,perf_counter
from itertools import permutations
from math import factorial
import argparse

from algofoundry.round_controls import direct,DIRECT
from algofoundry.round_sparse import Sparse
from algofoundry.round_development import known
from algofoundry.round_dag import collect
from algofoundry.rounding import proposal,FIXED
from algofoundry.scan_search import read,save
from algofoundry.scan import check


# This pilot predates three extra controls in the subsequent trial.
# Reproducing it must be independent of later additions to the registry.
PILOT_FIXED=("first","smallest","largest","easiest","exposed","tournament",
             "penalty","worst","minimax","mean")
PILOT_DIRECT=("nearest","quadratic","quadratic-first","quadratic-exposed","damped")


def alternatives(g):
    # For each first choice, count its share of working complete orders.
    cap=g.limit*g.gain
    paths={-i-1:int(cost<=cap) for i,cost in enumerate(g.terminals)}
    for width,layer in sorted(g.levels.items()):
        for tag,features,kids in layer:
            paths[tag]=sum(paths[x] for x in kids)/width
    check(abs(paths[g.root]*factorial(g.spec.size)-g.evidence["valid"])<1.e-6,"wrong mass")
    if g.root>=0 and g.spec.size in g.levels:
        for tag,features,kids in g.levels[g.spec.size]:
            if tag==g.root:
                return [round(paths[x]*factorial(g.spec.size-1)) for x in kids]
    return [g.evidence["valid"]//g.spec.size]*g.spec.size


def commute(f):
    original=f.rounded()
    changed=[set() for _ in original]
    for j in range(len(original)):
        _,q=f.take(j)
        for i,t in zip(q.labels,q.rounded()):
            if original[i]!=t:
                changed[j].add(i)
                changed[i].add(j)
    return [j for j,conflicts in enumerate(changed) if not conflicts]


def expand(o,f):
    values=[]
    for order in permutations(f.labels):
        x=f
        z=[None]*len(order)
        for i in order:
            t,x=x.take(x.labels.index(i))
            z[i]=t
        values.append(dict(order=order,coords=z))
    return values


def run(sparse,out,cost):
    start,wall=process_time(),perf_counter()
    check(set(PILOT_FIXED)<=set(FIXED) and set(PILOT_DIRECT)<=set(DIRECT),
          "a pilot method is no longer implemented")
    programs=read(sparse)["sequence"]
    check(len(programs)==3,"expected the three pilot scores")
    actors={m:m for m in PILOT_FIXED}
    actors.update({f"short-{j}":Sparse(u["rule"]) for j,u in enumerate(programs)})
    summary={}
    counterexample=None
    for tag in ("derivative","forecast","block"):
        rows={}
        total=Counter()
        for key,opt,gain,f in known(tag):
            g=collect(opt,gain,f,True)
            answers={m:proposal(opt,f,gain,a) for m,a in actors.items()}
            answers.update({m:direct(opt,gain,m) for m in PILOT_DIRECT})
            info=g.evidence
            total.update(grids=1,states=sum(info["states"]),leaves=info["states"][0],arcs=g.arcs,
                         orders=factorial(g.spec.size),some=int(info["valid"]>0),
                         every=int(info["valid"]==factorial(g.spec.size)))
            for name,reply in answers.items():
                total[name]+=int(reply["success"])
                if name not in PILOT_DIRECT:
                    check([list(reply["coords"]),reply["cost"]] in info["outcomes"],"missing leaf")
            counts=alternatives(g)
            root=f.at_gain(gain)
            local=commute(root)
            bad=[j for j in local if counts[j]==0 and max(counts)>0]
            total["unsafe"]+=int(bool(bad))
            total["local"]+=int(bool(local) and max(counts)>0)
            if bad and g.spec.size<=5 and (counterexample is None or counterexample["free"]>g.spec.size):
                table=expand(opt,root)
                for row in table:
                    row["cost"]=opt.spec.test(opt.spec.construct(row["coords"],gain),gain)
                    row["valid"]=row["cost"]<=gain*opt.limit
                counterexample=dict(name=key,tag=tag,free=g.spec.size,gain=gain,
                      threshold=str(gain*opt.limit),initial=root.rounded(),bad=bad,orders=table)
            rows[key]=dict(gain=gain,first=counts,local=local,unsafe=bad,graph=info,
                           actions={k:[v["order"],v["cost"]] for k,v in answers.items()})
        summary[tag]=dict(totals=dict(total),cases=rows)
        print(tag,dict(total),flush=True)
    if counterexample:
        print("local obstruction",counterexample["name"],counterexample["bad"])
    save(out,dict(examples=summary,counterexample=counterexample))
    if cost:
        save(cost,dict(cpu=process_time()-start,elapsed=perf_counter()-wall))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sparse",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cost",type=Path)
    run(**vars(p.parse_args()))
