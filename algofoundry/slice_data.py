"""Record what each legal next choice costs under a common continuation."""
from dataclasses import asdict
from math import log,log1p,sqrt,floor
from pathlib import Path
from time import process_time,perf_counter
import argparse
import random
from .slices import Run,options,meter
from .signal import Spec,geometry
from .scan_search import save,read
from .scan import check

SOURCE="f2df82fecd8002ff90615e1c7f9e4bd0acceba5b"
FEATURES=("log_width","log_span","log_scatter","centrality","edge","outer",
          "offset","asymmetry","balance","touch","middle_bridge","rarity",
          "position","off_center","log_points","dimensions","rank_width","rank_span")


def describe(points,axes,gain):
    n=len(points)
    width=min(x.width for x in axes)
    span=min(x.span for x in axes)
    features=[]
    for a in axes:
        vals=[(row[a.index+1]*gain-a.a*row[0])/row[0] for row,_,_ in points]
        mean=sum(vals)/n
        variance=sum((y-mean)**2 for y in vals)/n
        std=sqrt(variance)
        midpoint=(a.low+a.high)/2
        t=max(0,min(a.width-1,floor(midpoint+.5)))
        less=sum(y<t for y in vals)
        greater=sum(y>t for y in vals)
        center=abs(mean-t)
        measure=max(a.span,1.e-12)
        rarity=abs(mean-round(mean))/max(std,1.e-10)
        features.append([
            log(a.width),log(max(a.span,1.e-10)),log(max(std,1.e-10)),
            center/measure,a.edge/measure,max(-a.low,a.high-a.width+1)/measure,
            abs(midpoint-t)/measure,abs(midpoint-mean)/measure,
            4*less*greater/(n*n),(n-less-greater)/n,std/measure,
            log1p(min(rarity,1.e6)),a.index/8.,abs(midpoint-round(midpoint)),log(n)/4.,
            len(axes)/8.,float(a.width==width),float(a.span==span)])
    return features


class Capped(Run):
    """Early censoring preserves comparisons with the incumbent.
    The score being learned is the number of interpolated records, plus
    one per sliced polytope. Keep all physical work counters separately.
    """
    def descend(self,points,free,gain,assignment,actions=None):
        if expense(self.totals)>=self.cutoff:
            raise StopIteration
        return super().descend(points,free,gain,assignment,actions)


def expense(work):
    return work["blends"]+work["sections"]


def plus(dest,source):
    for k,v in source.items():
        if k=="largest":
            dest[k]=max(dest[k],v)
        else:
            dest[k]+=v


class Experiments(Run):
    def __init__(self,geo,rule,policy="middle",cap=64):
        super().__init__(geo,rule,policy,limit=4_000_000)
        self.examples=[]
        self.counter=meter()
        self.cap=cap

    def follow(self,points,free,gain,assignment,x):
        if len(free)<2 or len(self.examples)>=self.cap:
            return super().follow(points,free,gain,assignment,x)
        index=len(self.examples)
        self.examples.append(None)
        begin=self.totals.copy()
        result=super().follow(points,free,gain,assignment,x)
        work={k:self.totals[k]-begin[k] for k in ("sections","pairs","blends")}
        current=expense(work)
        axes=options(points,free,gain,self.counter)
        tries=[]
        for a in axes:
            complete=True
            if a.index==x.index:
                counts=work
            else:
                q=Capped(self.geo,self.actor,self.value_mode,limit=4_000_000)
                q.cutoff=max(4*current,32)
                try:
                    out=q.follow(points,free,gain,assignment,a)
                    check(bool(out)==bool(result),"counterfactual changed feasibility")
                except StopIteration:
                    complete=False
                plus(self.counter,q.totals)
                counts={k:q.totals[k] for k in ("sections","pairs","blends")}
            tries.append([counts["sections"],counts["pairs"],counts["blends"],int(complete)])
        self.examples[index]=dict(gain=gain,assigned=[None if j in free else a for j,a in
                                  enumerate(assignment)],axis=x.index,free=list(free),
                                  feasible=bool(result),values=describe(points,axes,gain),work=tries)
        return result


def source_tasks(stage,n):
    rng=random.Random(f"{SOURCE}/{stage}/filters")
    choices=((3,4),(4,5,6),(5,6,7))[stage]
    start=4
    for j in range(n):
        size=choices[j%len(choices)]
        k=rng.randrange(start,(13,16,19)[stage])
        r=k+size
        weights=()
        if j%4 in (1,3):
            weights=tuple(rng.randrange(16,25) for _ in range(r+1))
        if j%4==2:
            weights=tuple(rng.randrange(2,6) for _ in range(r+1))
        tol=rng.choice(("1/50","1/100","1/200","1/125"))
        spec=Spec(k,r,noise=weights,tolerance=tol)
        yield f"{stage}-{j:03}",spec


def one(geo,rule):
    solver=Experiments(geo,rule)
    result=solver.solve()
    return dict(spec=asdict(geo.spec),real=str(geo.real),rule=rule,
                result=result,alternatives=solver.counter,examples=solver.examples)


def collect(out,cost,number,resume):
    out.mkdir(exist_ok=resume,parents=True)
    if cost:
        cost.mkdir(exist_ok=resume,parents=True)
    save(out/"config.json",dict(source=SOURCE,columns=FEATURES,count=number,stages=3))
    for stage in range(3):
        for j,(key,spec) in enumerate(source_tasks(stage,number)):
            name=key+".json"
            if resume and (out/name).exists() and (not cost or (cost/name).exists()):
                data=read(out/name)
                check(data["spec"]["k"]==spec.k and data["spec"]["n"]==spec.n and
                      data["spec"]["tolerance"]==spec.tolerance and
                      tuple(data["spec"]["noise"])==spec.noise,"stale source")
                continue
            cpu,elapsed=process_time(),perf_counter()
            geo=geometry(spec)
            prep=process_time()-cpu
            rule=("mrv-span","tail","span","corner","mrv-spread")[j%5]
            data=one(geo,rule)
            save(out/name,data)
            timing=dict(setup=prep,cpu=process_time()-cpu,elapsed=perf_counter()-elapsed)
            if cost:
                save(cost/name,timing)
            examples=data["examples"]
            positives=sum(len(set(a[0]+a[2] for a in row["work"]))>1 for row in examples)
            print(key,spec.k,spec.size,len(geo.points),data["result"]["result"]["bits"],
                  len(examples),positives,expense(data["result"]["work"]),expense(data["alternatives"]),
                  round(timing["cpu"],4),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--cost",type=Path)
    parser.add_argument("--number",type=int,default=48)
    parser.add_argument("--resume",action="store_true")
    collect(**vars(parser.parse_args()))
