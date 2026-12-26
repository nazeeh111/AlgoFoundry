"""Measure transfer over training-optimal interval programs, never use it to fit."""
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path
from resource import getrusage,RUSAGE_CHILDREN
from subprocess import run
import json

from algofoundry.read_memory import Memory,price,cost
from algofoundry.train_correction import clock,duration,read,save
from algofoundry.two_attempts import require
from bench.fit_order import example_bank


def encode(train,test,root,width):
    """Equal first values are indivisible. Only the source supplies a bound."""
    by=defaultdict(lambda:[[],[]])
    for j,sample in enumerate((train,test)):
        for x,h in sample:
            by[x[root]][j].append(h)
    labels=sorted(by)
    yield f"{width} {root} {len(labels)}"
    for t in labels:
        source,target=by[t]
        lower=min(sum(cost(h,1<<root|1<<i,width) for h in source)
                  for i in range(width) if i!=root)
        yield f"{t} {lower} {len(source)} {len(target)}"
        for h in [*source,*target]:
            yield " ".join(map(str,(len(h),*h)))


def solve(binary,train,test,reference,stats_only=False):
    d=len(train[0][0])
    root=reference["first"]
    payload=("\n".join(encode(train,test,root,d))+"\n").encode()
    args=[str(binary.resolve())]
    if stats_only:
        args.append("--shape")
    output=run(args,input=payload,capture_output=True)
    if output.returncode:
        raise RuntimeError(output.stderr.decode()[:2000])
    r=json.loads(output.stdout)
    require(r["minimum"]==reference["second_lower"] and r["cuts"]==reference["minimum_cuts"],
            "different training optimum")
    if not stats_only:
        for side in ("best","worst"):
            item=r[side]
            w=Memory.load(item["program"])
            require(len(w.cuts)==r["cuts"] and w.first==root,"wrong lookup size")
            for cohort,total in ((train,r["minimum"]),(test,item["cost"])):
                require(sum(price(w.order(x),h,d) for x,h in cohort)==total,"witness cost")
    return r


def children():
    used=getrusage(RUSAGE_CHILDREN)
    return used.ru_utime+used.ru_stime


def compute(binary,out,timing,shape):
    mark=clock()
    bank=example_bank(Path("results/read-store"))
    one=sum(read("results/unpriced-sequence.json"),[])
    two=read("results/unpriced/balanced.json")["inputs"]
    require(len(one)==len(two)==2160,"invalid schedule")
    out.mkdir(parents=True,exist_ok=False)
    times={"setup":duration(mark)}
    for key,source,other in (("stage-5",one,two),("balanced",two,one)):
        occupied=set(map(tuple,source))
        train=[bank[tuple(t)] for t in source]
        test=[bank[tuple(t)] for t in other if tuple(t) not in occupied]
        require(len(test)==1815,"incorrect alternate sample")
        reference=read("results/read-memory/"+key+".json")
        mark=clock()
        before=children()
        r=solve(binary,train,test,reference,shape)
        host=duration(mark)
        child=children()-before
        times[key]=dict(cpu=host["cpu"]+child,wall=host["wall"],parent_cpu=host["cpu"],solver_cpu=child)
        save(out/(key+".json"),r)
        print(key,r["cuts"],r["possible_edges"],r["largest_layer"],
              [r[s]["cost"] for s in ("best","worst") if s in r],times[key],flush=True)
    save(timing,times)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--binary",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    p.add_argument("--shape",action="store_true")
    compute(**vars(p.parse_args()))
