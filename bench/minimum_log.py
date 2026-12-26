"""Find the retained trajectories and short weighted proof for the combined section."""
from argparse import ArgumentParser
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

from algofoundry.anticipate import PrefixModel
from algofoundry.evidence import Compression,extra_successes,outcomes
from algofoundry.scan_search import read,save
from algofoundry.train_correction import clock,duration,prepare
from algofoundry.two_attempts import START,EXPLORE,Segment,require


def describe(source,task):
    opt=task.opt
    def scaled(v):
        return [str(Fraction(a,opt.denominator)) for a in v]
    return dict(spec=source["spec"],bits=source["bits"],real=str(opt.real),
                row=scaled(opt.row),dual=scaled(opt.dual),inactive=[i for i,_ in opt.directions])


def run(inputs,out,timing):
    tick=clock()
    out.mkdir(parents=True,exist_ok=False)
    rows=read(inputs)
    segment=Segment(START,EXPLORE)
    tasks=[prepare(t) for t in rows]
    measured=[outcomes(segment,t) for t in tasks]
    setup=duration(tick)
    costs=[dict(key=r["key"],trials=[["".join(map(str,z.path)),t.log[z.path].cost] for z in items])
           for r,t,(items,_) in zip(rows,tasks,measured,strict=True)]
    save(out/"measured.json",costs)
    print(sum(len(t.log) for t in tasks),"reachable outcomes",flush=True)
    tick=clock()
    g=Compression(measured,segment.top)
    built=duration(tick)
    print(g.shape,len(g.required),"compulsory",flush=True)
    tick=clock()
    take,price,tests,history=g.solve()
    solving=duration(tick)
    print(len(take),"retained",len(tests),"challengers",flush=True)
    require(all(i>=0 for x,y,i,w in tests),"expected one omission per challenger")
    tick=clock()
    support=defaultdict(set)
    keep=defaultdict(set)
    good=defaultdict(set)
    for index,(i,p,fail) in enumerate(g.labels):
        if index in g.required:
            support[i].add(p)
        if index in take:
            keep[i].add(p)
        if not fail:
            good[i].add(p)
    retained=[]
    witnesses=[]
    for i,(r,t) in enumerate(zip(rows,tasks,strict=True)):
        model=PrefixModel(t.h,t.split,segment)
        prices=[(*[z.path for z in model.run(x,y,lambda p:False)],w)
                for x,y,k,w in tests if i!=k]
        name=r["key"]
        code=lambda p:"".join(map(str,p))
        for p in extra_successes(prices,support[i],good[i],price):
            require(p not in keep[i],"redundant proof")
            witnesses.append((name,code(p)))
        log=[(code(p),p in good[i]) for p in sorted(keep[i])]
        retained.append(dict(task=name,geometry=describe(r,t),observed=log))
    audit=dict(capacity=price,multipliers=[(x,y,rows[i]["key"],w) for x,y,i,w in tests],
               success=witnesses)
    save(out/"retained.json",retained)
    save(out/"audit-labels.json",audit)
    save(out/"history.json",dict(shape=g.shape,labels=len(g.labels),compulsory=len(g.required),
         optional=g.n,auxiliary=g.m-g.n,**history))
    save(timing,dict(reach=setup,prepare=built,optimize=solving,lower=duration(tick)))
    print("Audit needs",len(witnesses),"additional successes")


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--inputs",type=Path,default=Path("results/correction-inputs.json"))
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    run(**vars(p.parse_args()))
