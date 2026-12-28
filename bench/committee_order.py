"""Change only when each entire episode first appears in cumulative training."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import accumulate
from pathlib import Path
from subprocess import run,PIPE
import json
from algofoundry.two_attempts import require
from .committee_train import selection,source_levels,SIZES


def mixed(lessons):
    levels=source_levels(lessons)
    rank=sorted(range(len(levels)),key=lambda i:sha256(f"AlgoFoundry/order/v1/{i}".encode()).digest())
    bounds=[0,*accumulate(SIZES)]
    schedule=[-1]*len(levels)
    for k,(a,b) in enumerate(zip(bounds,bounds[1:])):
        for i in rank[a:b]:
            schedule[i]=k
    lines=lessons.splitlines(keepends=True)
    j=1
    for i,stage in enumerate(schedule):
        label,episode,old=lines[j].split()
        require(int(old)==levels[i],"header order")
        lines[j]=b" ".join((label,episode,str(stage).encode()))+b"\n"
        _,x,y,z=map(int,lines[j+1].split())
        j+=3+x+y+z
    require(j==len(lines),"incomplete assignment")
    return b"".join(lines),schedule


def save(path,obj):
    data=(json.dumps(obj,separators=(",",":"),sort_keys=True)+"\n").encode()
    with path.open("xb") as dest:
        dest.write(data)
    require(path.read_bytes()==data,"output changed")
    return sha256(data).hexdigest()


def fit(driver,stream,folder):
    original=stream.read_bytes()
    source=sha256(original).hexdigest()
    require(source=="c8d834932d23a650c159f19d8f47f66d70b40758f02479db594d104b57b3da64","unexpected lessons")
    text,cohort=mixed(original)
    folder.mkdir(parents=True,exist_ok=True)
    trace=folder/"mixed-clock.json"
    target=folder/"mixed.json"
    require(not trace.exists() and not target.exists(),"choose a fresh destination")
    print("mixed inputs",sha256(text).hexdigest(),flush=True)
    job=run([str(driver.resolve()),"growing"],input=text,stdout=PIPE,stderr=PIPE,check=True)
    ledger=selection(job.stdout.decode(),"growing",text)
    ledger["curriculum"]=dict(method="order-v1",original=source,groups=cohort)
    charges=[]
    for stage,line in zip(ledger["stages"],job.stderr.decode().splitlines(),strict=True):
        kind,index,n,count,old,arrow,cost,i,j,tick,elapsed=line.split()
        require(kind=="growing" and arrow=="->" and int(index)==len(charges)
                and len(stage["episodes"])==int(n) and int(count)==stage["states"]
                and (int(old),int(cost))==(stage["previous"],stage["queries"])
                and list(map(int,(i,j,tick)))==stage["trials"][stage["trial"]][:3]
                and 0<float(elapsed)<1e6,"stage receipt")
        charges.append(float(elapsed))
        print(line,flush=True)
    digest=save(target,ledger)
    save(trace,dict(summary=digest,cpu=charges))
    print("mixed",digest,sum(charges),ledger["stages"][-1]["weights"],flush=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("driver","stream","folder"):
        p.add_argument("--"+name,type=Path,required=True)
    fit(**vars(p.parse_args()))
