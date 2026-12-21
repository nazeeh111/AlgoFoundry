"""A locked neighboring-width test and a separate retrospective fallback test."""
from hashlib import sha256
from pathlib import Path
from time import perf_counter,process_time
import argparse

from algofoundry.band import design
from algofoundry.scan_search import read,save
from algofoundry.scan import check

LOCK="935408a47b50c0526bbf19ae492c543c9d0b1404"


def tasks(root):
    for r in range(10,20):
        middle=3*2**r+3*(-1)**r+4
        for b in (-1,0,1):
            yield f"triple-{r}-{b+1}",middle+b
    for k in (16,20,24,32,40,64,96,128,192,256,512,1024):
        samples=read(root/"wide"/f"band-{k}.json")["rows"]
        for i,d in enumerate(samples):
            if d["minimum"] is None:
                yield f"fallback-{k}-{i:03}",d["width"]
    for r in range(7,14):
        yield f"old-{r}",4+2**r
    for n in (100,199,775,1536,1537,1538,12292):
        yield f"extra-{n}",n


def evaluate(root,out,cost=None,resume=False):
    ids=dict(tasks(root))
    sources=("algofoundry/band.py","bench/window.py","docs/window-plan.md")
    setup=dict(lock=LOCK,widths=ids,files={k:sha256(Path(k).read_bytes()).hexdigest() for k in sources})
    check(len(ids)==118 and len(set(ids.values()))==118,"width inventory")
    for path in (out,cost):
        if path:
            path.mkdir(parents=True,exist_ok=resume)
            save(path/"inputs.json",setup)
    for i,(key,n) in enumerate(ids.items(),1):
        dest=out/(key+".json")
        if resume and dest.exists() and (not cost or (cost/dest.name).exists()):
            check(read(dest)["width"]==n,"stale record")
            continue
        cpu,wall=process_time(),perf_counter()
        result=design(n)
        price=dict(cpu=process_time()-cpu,wall=perf_counter()-wall)
        save(dest,result)
        if cost:
            save(cost/dest.name,dict(price,digest=sha256(dest.read_bytes()).hexdigest()))
        print(i,key,n,result["bits"],result.get("reason",""),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results"))
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cost",type=Path)
    p.add_argument("--resume",action="store_true")
    evaluate(**vars(p.parse_args()))
