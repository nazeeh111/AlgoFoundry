"""Build decision trees for the previously observed one-dimensional tasks."""
from dataclasses import asdict
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
from time import perf_counter,process_time
import argparse
import json
import zlib

from .adjacent import INPUTS,RULES,chain,tree,select
from .round_space import Request,exchange
from .rounding import frame
from .scan import check
from .scan_search import save,read


def source(root,early):
    for group in ("section-source","section-panel"):
        for path in sorted((root/group).glob("*-*.json")):
            d=read(path)
            r=d["spec"]
            tag="derivative" if not r["future"] else "forecast" if len(r["future"])==1 else "block"
            spec=Request(tag,r["k"],r["n"]-r["k"],noise=tuple(r["noise"]),tolerance=r["tolerance"])
            if group=="section-source":
                yield path,spec,d["result"]["result"]["bits"],d["real"]
            else:
                yield path,spec,d["bits"],d["geometry"]["norm"]
    if not early:
        folder=root/"round-panel"
        keys=read(folder/"inputs.json")["cases"]
        check(len(keys)==210,"incomplete prior panel")
        for key in keys:
            path=folder/(key+".json")
            d=read(path)
            yield path,Request.parse(d["spec"]),d["threshold"]["bits"],d["real"]


def digest(data):
    return sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def follow(levels,actor):
    j=0
    for layer in levels:
        j=2*j+select(layer[j],actor)
    return j


def observed(spec,depth,real):
    opt=exchange(spec)
    check(opt.real==F(real),"different real reference")
    gain=1<<depth
    schedule=chain(frame(opt),gain)
    levels,costs,outputs=tree(opt,gain,schedule)
    ceiling=opt.limit*gain
    indices={name:follow(levels,name) for name in RULES}
    check(indices["nearest"]==0,"wrong nearest path")
    return dict(spec=asdict(spec),bits=depth,real=str(opt.real),limit=str(opt.limit),
                order=[h.label for h in schedule[1]],costs=costs,
                branches=digest(encode(levels)),signals=digest(encode(outputs)),
                valid=sum(v<=ceiling for v in costs),indices=indices),levels


def cached(meta,path):
    raw=zlib.decompress(path.read_bytes())
    check(digest(raw)==meta["branches"],"corrupt decision cache")
    return json.loads(raw)


def run(root,out,cache,early=False,cost=None,resume=False):
    files=("round_space","rounding","adjacent","adjacent_data")
    tasks=list(source(root,early))
    inputs={p.stem:digest(p.read_bytes()) for p,s,a,v in tasks}
    check(len(inputs)==len(tasks)==(252 if early else 462),"source inventory")
    manifest=dict(inputs=inputs,files={k:digest(Path("algofoundry",k+".py").read_bytes())
                  for k in files},features=list(INPUTS),early=early)
    for folder in (out,cache,cost):
        if folder:
            folder.mkdir(parents=True,exist_ok=resume)
            save(folder/"inputs.json",manifest)
    for j,(p,spec,bits,real) in enumerate(tasks,1):
        dest=out/p.name
        local=cache/(p.stem+".z")
        if resume and dest.exists() and (not cost or (cost/p.name).exists()):
            old=read(dest)
            check(Request.parse(old["spec"])==spec and old["bits"]==bits,"stale observation")
            if bits is None or local.exists() and len(cached(old,local))==spec.size-1:
                continue
        start=process_time(),perf_counter()
        if bits is None:
            result=dict(spec=asdict(spec),bits=None)
        else:
            result,levels=observed(spec,bits,real)
            raw=encode(levels)
            if local.exists():
                check(zlib.decompress(local.read_bytes())==raw,"obsolete feature cache")
            else:
                with local.open("xb") as stream:
                    stream.write(zlib.compress(raw,3))
        save(dest,dict(key=p.stem,**result))
        if cost:
            save(cost/p.name,dict(cpu=process_time()-start[0],wall=perf_counter()-start[1]))
        if j%12==0 or j==len(tasks):
            print(j,p.stem,flush=True)


if __name__=="__main__":
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--root",type=Path,default=Path("results"))
    arg.add_argument("--out",type=Path,required=True)
    arg.add_argument("--cache",type=Path,required=True)
    arg.add_argument("--cost",type=Path)
    arg.add_argument("--early",action="store_true")
    arg.add_argument("--resume",action="store_true")
    run(**vars(arg.parse_args()))
