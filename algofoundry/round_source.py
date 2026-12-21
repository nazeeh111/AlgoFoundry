"""Generate derivative design experiments and replay their terminal outcomes."""
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from time import process_time,perf_counter
from fractions import Fraction as F
import argparse
import json
import random
import zlib

from .round_space import exchange,Request
from .rounding import frame,proposal
from .round_dag import collect,Diagram
from .scan import check
from .scan_search import read,save

SOURCE="7ae0cc003703ff1661e893e7ee4eef02de64d6d9"
KINDS=("reflected","trend","independent")


def experiment(stage,index):
    # A prefix is invariant to the total number of training cases.
    prng=random.Random(f"{SOURCE}/probe/{stage}/{index}")
    k=prng.randrange(4,20)
    s=4+index%4
    n=s+k
    if stage==0:
        a=[prng.randrange(10,22) for _ in range(n//2+1)]
        w=tuple(a[min(i,n-i)] for i in range(n+1))
    elif stage==1:
        base=prng.randrange(7,15)
        drift=prng.randrange(6,16)
        w=tuple(base+drift*i//n+prng.randrange(3) for i in range(n+1))
        if prng.randrange(2):
            w=w[::-1]
    else:
        w=tuple(prng.randrange(6,25) for _ in range(n+1))
    spec=Request("derivative",k,s,noise=w,tolerance=prng.choice(("1/100","1/75","1/125")))
    return f"{stage}-{index:04}",spec


def sources(number):
    for i in range(number):
        for stage in range(len(KINDS)):
            yield experiment(stage,i)


def storage(data):
    return json.dumps(data,separators=(",",":"),sort_keys=True,allow_nan=False).encode()


def code_files():
    return {path:sha256(Path(path).read_bytes()).hexdigest() for path in (
        "algofoundry/round_space.py","algofoundry/rounding.py","algofoundry/round_source.py",
        "algofoundry/round_dag.py")}


def trial(name,spec):
    opt=exchange(spec)
    beginning=frame(opt)
    # Calibrate the grid using the deterministic minimum-variance rule.
    # Search a neighborhood, including a non-dyadic gain to vary phases.
    pilot=[]
    for a in range(48):
        gain=1<<a
        v=proposal(opt,beginning,gain,"smallest")
        pilot.append([gain,v["cost"],list(v["coords"])])
        if v["success"]:
            break
    check(v["success"] and gain>=4,"invalid calibration")
    rng=random.Random(f"{SOURCE}/gain/{name}")
    gains=[gain//2,gain,rng.randrange(gain//2+1,gain)]
    log=dict(name=name,spec=asdict(spec),support=opt.support,real=str(opt.real),
             limit=str(opt.limit),calibration=pilot,episodes=[])
    cache=[]
    for C in gains:
        g=collect(opt,C,beginning)
        data=[g.levels,g.terminals]
        log["episodes"].append(dict(gain=C,trace=g.evidence,edges=g.arcs,
            features=sha256(storage(data)).hexdigest()))
        cache.append(data)
    return log,cache


def cached(row,path):
    records=json.loads(zlib.decompress(path.read_bytes()))
    spec=Request.parse(row["spec"])
    graphs=[]
    for item,data in zip(row["episodes"],records,strict=True):
        levels,values=data
        layers={int(n):group for n,group in levels.items()}
        check(len(layers)==len(levels) and all(str(v) in levels for v in layers)
              and sha256(storage([layers,values])).hexdigest()==item["features"],"cache identity")
        graph=Diagram(item["trace"]["root"],layers,tuple(values),spec,item["gain"],
                      F(row["real"]),F(row["limit"]),item["trace"])
        check(graph.arcs==item["edges"],"cached arc count")
        graphs.append(graph)
    return graphs


def run(number,out,cache,cost=None,resume=False):
    check(type(number) is int and 1<=number<=256,"case count")
    info=dict(source=SOURCE,stages=KINDS,files=code_files())
    for folder in (out,cache,cost):
        if folder is None:
            continue
        folder.mkdir(exist_ok=resume,parents=True)
        save(folder/"inputs.json",info)
    for name,spec in sources(number):
        record=out/(name+".json")
        archive=cache/(name+".z")
        receipt=cost/(name+".json") if cost else None
        if resume and record.exists():
            d=read(record)
            check(d["name"]==name and spec==Request.parse(d["spec"]),"stale experiment")
            if archive.exists() and (receipt is None or receipt.exists()):
                check(len(cached(d,archive))==3,"incomplete cached experiment")
                continue
        cpu,wall=process_time(),perf_counter()
        data,graphs=trial(name,spec)
        payload=zlib.compress(storage(graphs),1)
        save(record,data)
        if archive.exists():
            check(zlib.decompress(archive.read_bytes())==zlib.decompress(payload),"stale cache")
        else:
            with archive.open("xb") as f:
                f.write(payload)
        check(len(cached(read(record),archive))==3,"uncached experiment")
        log=dict(cpu=process_time()-cpu,elapsed=perf_counter()-wall)
        if receipt and not receipt.exists():
            save(receipt,log)
        print(name,spec.k,spec.size,[v["trace"]["valid"] for v in data["episodes"]],
              sum(v["edges"] for v in data["episodes"]),round(log["cpu"],5),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--number",type=int,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cache",type=Path,required=True)
    p.add_argument("--cost",type=Path)
    p.add_argument("--resume",action="store_true")
    run(**vars(p.parse_args()))
