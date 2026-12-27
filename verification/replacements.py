"""Compare every chosen ID and label to the earlier independently verified traces."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import median
from subprocess import run
import json
import runpy

inputs=runpy.run_path(str(Path(__file__).with_name("committee_inputs.py")))
check=inputs["check"]
base=Path("results/experiment-order")
sources={"numerical":"source","pilot":"pilot","study":"study"}


def trace(raw):
    totals={}
    reports={}
    for key,name in sources.items():
        account=json.loads((base/(name+"-check.json")).read_bytes())
        totals[key]=account["total"]["impact"]["price"]
        records=json.loads((base/(name+".json")).read_bytes())["experiments"]
        reports[key]={k:r for k,r in records.items() if k!="registry"}
    stats={k:Counter() for k in sources}
    for row,line in zip(inputs["data"](),raw.splitlines(),strict=True):
        part,name,_,_,facts,_=row
        origin,episode,visits,count,loss,*numbers=line.decode("ascii").split()
        check((part,name)==(origin,episode),"different task")
        report=reports[part].pop(name)
        catalogue=[[i,j,int(z)] for i,flags in enumerate(facts) for j,z in enumerate(flags)]
        keys=list(map(int,numbers))
        check(len(set(keys))==len(keys) and all(0<=k<len(catalogue) for k in keys),"repeated or invalid ID")
        path=[catalogue[k] for k in keys]
        check(path==report["actors"]["impact"]["path"] and int(loss)==report["loss"],
              "different historical search path")
        check(int(visits)==1+sum(e[2] for e in path) and
              len(keys)<=int(count)<=int(visits)*len(facts),"invalid sensitivity count")
        stats[part].update(tasks=1,purchases=len(keys),states=int(visits),responses=int(count))
    for k in sources:
        check(not reports[k] and stats[k]["purchases"]==totals[k],"missing history")
    return dict(groups=stats,totals=sum(stats.values(),Counter()),digest=sha256(raw).hexdigest())


def paired(raw,total):
    rounds=[]
    lines=raw.decode("ascii").splitlines()
    check(len(lines)==16,"missing times")
    scale=None
    for k in range(8):
        row={}
        for j in (0,1):
            batch,mode,cases,ticks,hz=lines[k*2+j].split()
            check(int(batch)==k and mode==("joint","separate")[(k+j)%2] and
                  int(cases)==total and min(int(ticks),int(hz))>0,"order or clock")
            if scale is None:
                scale=int(hz)
            check(int(hz)==scale,"incompatible clocks")
            row[mode]=int(ticks)
        rounds.append(row)
    return dict(rounds=rounds,ticks_per_second=scale,
                median_ratio=median(x["joint"]/x["separate"] for x in rounds))


def compare(f,doc):
    blob=(json.dumps(doc,sort_keys=True,separators=(",",":"))+"\n").encode()
    if not f.exists():
        with f.open("xb") as w:
            w.write(blob)
    check(f.read_bytes()==blob,"inconsistent evidence "+str(f))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    src=p.add_mutually_exclusive_group(required=True)
    src.add_argument("--driver",type=Path)
    src.add_argument("--log",type=Path)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--times",type=Path)
    p.add_argument("--timing-out",type=Path)
    a=p.parse_args()
    check((a.times is None)==(a.timing_out is None),"supply both time paths")
    if a.driver:
        binary=a.driver.resolve()
        sample=run([binary,"synthetic"],stdout=-1,check=True).stdout
        check(sample==b"synthetic 56160 185516\n","different synthetic enumeration")
        table=inputs["reconstruct"]()
        data=run([binary,"check"],input=table,stdout=-1,check=True).stdout
        if a.times:
            with a.times.open("xb") as f:
                run([binary,"speed"],input=table,stdout=f,check=True)
    else:
        data=a.log.read_bytes()
    result=trace(data)
    compare(a.out,result)
    print(result["totals"],result["digest"])
    if a.times:
        timing=paired(a.times.read_bytes(),result["totals"]["purchases"])
        timing["trace"]=result["digest"]
        compare(a.timing_out,timing)
        print("Median paired ratio",timing["median_ratio"])
