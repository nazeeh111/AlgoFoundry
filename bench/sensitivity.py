"""Continuous profiles at opposite phases. No integer rounding of the free v."""
from fractions import Fraction as F
from hashlib import sha256
from math import isqrt
from pathlib import Path
from time import perf_counter,process_time
import argparse

from algofoundry.compressed import Compressed
from algofoundry.scan import check
from algofoundry.scan_search import save,read

LOCK="3f2545120e326375381d6e292485cca55f44a325"
INPUTS=("bench/sensitivity.py","docs/sensitivity-plan.md","algofoundry/missing.py",
        "algofoundry/compressed.py","algofoundry/scan.py","algofoundry/scan_search.py")


def solve(n,timed):
    h=n-4
    d=isqrt(n*200076084670672923**2)//10**18
    model=timed("setup",Compressed,n,48)
    def get():
        _,x,y=model.optimum()
        result=dict(width=n,phase=d,terms=model.J+1,radius=model.K,precision=48,
                    real=[str(x),str(y)])
        for label,sign in (("positive",1),("negative",-1)):
            v=F(sign*2*d-h*n,h*h*n)
            result[label]=model.median(v,1)
        result["queries"]=model.queries
        result["endpoints"]=model.moment_evaluations
        return result
    return timed("profiles",get)


def run(out,cost=None,resume=False):
    schedule={str(r):(1<<r)+17 for r in (12,16,20,24,32,40,48,56)}
    spec=dict(lock=LOCK,widths=schedule,files={k:sha256(Path(k).read_bytes()).hexdigest() for k in INPUTS})
    for folder in (out,cost):
        if folder:
            folder.mkdir(parents=True,exist_ok=resume)
            save(folder/"inputs.json",spec)
    for r,n in schedule.items():
        path=out/(r+".json")
        if resume and path.exists() and (not cost or (cost/path.name).exists()):
            check(read(path)["width"]==n,"different observed phase")
            if cost:
                check(read(cost/path.name)["digest"]==sha256(path.read_bytes()).hexdigest(),"clock identity")
            continue
        prices={}
        def timed(label,fn,*args):
            start=process_time(),perf_counter()
            result=fn(*args)
            prices[label]=[process_time()-start[0],perf_counter()-start[1]]
            return result
        record=solve(n,timed)
        save(path,record)
        if cost:
            save(cost/path.name,dict(digest=sha256(path.read_bytes()).hexdigest(),prices=prices))
        print(r,n,record["phase"],record["positive"],record["negative"],record["terms"],
              round(sum(u[0] for u in prices.values()),4),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--cost",type=Path)
    p.add_argument("--resume",action="store_true")
    run(**vars(p.parse_args()))
