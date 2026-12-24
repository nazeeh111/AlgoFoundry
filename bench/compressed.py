"""Frozen critical widths plus an exposed set of previous band certificates."""
from hashlib import sha256
from math import isqrt
from pathlib import Path
from time import process_time,perf_counter
import argparse

from algofoundry import band,compressed,wide
from algofoundry.scan import check
from algofoundry.scan_search import read,save
from verification import band as bands,compressed as coefficients,wide as phases

LOCK="7c8ee0d8259489966088a8b9f704dfc9cf45c7c1"
INPUTS=("algofoundry/compressed.py","algofoundry/missing.py","algofoundry/scan.py",
        "algofoundry/scan_search.py","algofoundry/band.py","algofoundry/wide.py",
        "verification/compressed.py","verification/band.py","verification/wide.py",
        "bench/compressed.py","docs/compressed-plan.md")


def tasks(root):
    for r in range(24,65,8):
        X=1<<r
        num=2*200076084670672923*isqrt(X)
        den=10**18
        near=isqrt(num//den)
        near+=int((2*near+1)**2*den<=4*num)
        for i in (-1,0,1):
            yield f"critical-{r}-{i+1}",X+4+near+i
    old=read(root/"window"/"inputs.json")
    yield from sorted(old["widths"].items())


def evaluate(n,challenge,timed):
    result=dict(width=n)
    for p in (16,32) if challenge else (16,):
        label=f"p{p}"
        model=timed(label+"_setup",compressed.Compressed,n,p)
        doc,counts=timed(label+"_solve",model.solve)
        receipt=timed(label+"_read",coefficients.verify,doc)
        result[label]=dict(certificate=doc,work=counts,verified=receipt)
        if doc["minimum"] is not None:
            break
    if challenge:
        baseline=timed("phase",wide.analyze,n)
        timed("phase_read",phases.verify,baseline)
        result["phase"]=baseline
        terms=2*((isqrt(9*n)-n%2)//2)+1+n%2
        if terms<100000:
            other=timed("band",band.design,n)
            if other["bits"] is not None:
                timed("band_read",bands.verify,other)
            result["band"]=other
    return result


def run(root,out,cost=None,resume=False):
    setup=dict(lock=LOCK,files={k:sha256(Path(k).read_bytes()).hexdigest() for k in INPUTS},
               widths=dict(tasks(root)))
    check(len(setup["widths"])==136,"width count")
    for folder in (out,cost):
        if folder:
            folder.mkdir(parents=True,exist_ok=resume)
            save(folder/"inputs.json",setup)
    for i,(key,n) in enumerate(setup["widths"].items(),1):
        path=out/(key+".json")
        if resume and path.exists() and (not cost or (cost/path.name).exists()):
            check(read(path)["width"]==n,"wrong prior case")
            if cost:
                check(read(cost/path.name)["sha256"]==sha256(path.read_bytes()).hexdigest(),"clock mismatch")
            continue
        prices={}
        def timed(label,fn,*args):
            cpu=process_time()
            wall=perf_counter()
            data=fn(*args)
            prices[label]=[process_time()-cpu,perf_counter()-wall]
            return data
        record=evaluate(n,key.startswith("critical-"),timed)
        save(path,record)
        if cost:
            save(cost/path.name,dict(sha256=sha256(path.read_bytes()).hexdigest(),timing=prices))
        print(i,key,n,{k:(r["upper"],r["minimum"]) for k,u in record.items()
                  if k in ("p16","p32","phase") for r in [u.get("certificate",u)]},
              record.get("band",{}).get("bits"),round(sum(v[0] for v in prices.values()),3),
              flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cost",type=Path)
    p.add_argument("--root",type=Path,default=Path("results"))
    p.add_argument("--resume",action="store_true")
    run(**vars(p.parse_args()))
