"""Recompute the signed sensitivities and all counterfactual terminal losses."""
from dataclasses import asdict
from fractions import Fraction as F
from pathlib import Path
from time import process_time,perf_counter
import argparse
import zlib
import numpy as np

from .scan import check
from .scan_search import read,save
from .round_space import exchange
from .rounding import frame
from .adjacent import chain,tree
from .adjacent_signals import Sensors,expand,FEATURES
from .adjacent_data import source,digest,encode


def make(spec,depth,real):
    o=exchange(spec)
    check(o.real==F(real),"real mismatch")
    C=1<<depth
    schedule=chain(frame(o),C)
    sensors=Sensors.make(o,C,schedule)
    layers,costs,coords=tree(o,C,schedule)
    signal=np.concatenate(expand(sensors,schedule,True))
    tests=np.concatenate(expand(sensors,schedule))
    check(signal.shape==(len(costs)-1,2,spec.n+1,5) and
          tests.shape==(len(costs)-1,2,len(FEATURES)),"tree feature layout")
    raw=signal.astype("<f8").tobytes()+tests.astype("<f8").tobytes()
    out=dict(spec=asdict(spec),bits=depth,real=str(o.real),limit=str(o.limit),order=sensors.order,
             branches=digest(encode(layers)),signals=digest(encode(coords)),costs=costs,
             valid=sum(z<=o.limit*C for z in costs),digest=digest(raw))
    return out,raw


def unpack(d,cache):
    raw=zlib.decompress((cache/(d["key"]+".z")).read_bytes())
    check(digest(raw)==d["digest"],"cache identity")
    s=d["spec"]
    m=s["k"]+s["size"]+1
    n=len(d["costs"])-1
    block=np.frombuffer(raw,dtype="<f8")
    end=n*2*m*5
    return block[:end].reshape(n,2,m,5),block[end:].reshape(n,2,len(FEATURES))


def run(root,out,cache,cost=None,resume=False):
    tasks=list(source(root,False))
    files=("adjacent","adjacent_signals","adjacent_data","round_space","rounding","marginal_source")
    manifest=dict(inputs={p.stem:digest(p.read_bytes()) for p,v,b,r in tasks},
                  files={x:digest(Path("algofoundry",x+".py").read_bytes()) for x in files})
    check(len(manifest["inputs"])==len(tasks)==462,"source count")
    for target in (out,cache,cost):
        if target is not None:
            target.mkdir(parents=True,exist_ok=resume)
            save(target/"inputs.json",manifest)
    for j,(p,s,bits,real) in enumerate(tasks,1):
        path=out/p.name
        memo=cache/(p.stem+".z")
        if resume and path.exists() and memo.exists() and (not cost or (cost/p.name).exists()):
            d=read(path)
            check(d["key"]==p.stem and d["bits"]==bits,"different record")
            unpack(d,cache)
            continue
        start=process_time(),perf_counter()
        check(bits is not None,"unresolved threshold")
        data,raw=make(s,bits,real)
        if j<=252:
            pilot=read(root/"adjacent-pilots"/"source"/p.name)
            check(all(pilot[k]==data[k] for k in ("branches","signals","costs","bits","order")),
                  "repeated source changed")
        if memo.exists():
            check(zlib.decompress(memo.read_bytes())==raw,"different cached inputs")
        else:
            with memo.open("xb") as f:
                f.write(zlib.compress(raw,3))
        save(path,dict(data,key=p.stem))
        unpack(read(path),cache)
        if cost:
            save(cost/p.name,dict(cpu=process_time()-start[0],wall=perf_counter()-start[1]))
        if j%20==0 or j in (252,462):
            print(j,p.stem,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results"))
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cache",type=Path,required=True)
    p.add_argument("--cost",type=Path)
    p.add_argument("--resume",action="store_true")
    run(**vars(p.parse_args()))
