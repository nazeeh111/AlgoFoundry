"""Registered construction experiment. No program updates occur in this module."""
from hashlib import sha256
from math import comb,gcd
from pathlib import Path
from time import perf_counter,process_time
import argparse
import json
import resource
import subprocess
from .scan import check,decode,primitive,reverse

MILESTONES=(1,10,100,1000,10000,100000,960799)
ORDERS=tuple(range(2,15))


def read(path):
    return json.loads(Path(path).read_bytes())


def save(path,data):
    raw=(json.dumps(data,separators=(",",":"),sort_keys=True)+"\n").encode()
    if path.exists():
        check(path.read_bytes()==raw,"existing file differs "+str(path))
        return
    tmp=path.with_name("."+path.name+".writing")
    tmp.write_bytes(raw)
    tmp.replace(path)


def derive(x,expected):
    """Independent of the scan. Evaluate the ordinary power conditions."""
    v=primitive(x)
    check(v and sum(v)==0,"not a signed difference")
    r=len(v)-1
    check(all(sum(z*j**i for j,z in enumerate(v))==0 for i in range(expected)),
          "premature variation")
    check(sum(z*j**expected for j,z in enumerate(v))!=0,"missing degree")
    scale=r//gcd(r,*(j*z for j,z in enumerate(v)))
    diff=[t*scale for t in v]
    g=sum(max(t,0) for t in diff)
    delta=sum(j*abs(t) for j,t in enumerate(diff))//r-g
    return dict(primitive=list(v),r=r,scale=scale,delta=delta,cost=2*(r+g+abs(delta)))


def maps():
    base=read("results/scan/training.json")
    extended=read("results/scan-expanded/history.json")
    original=[base["initial"]["choice"]]+[r["after"]["choice"] for r in base["rows"]["active"]["history"]]
    check(original[-1]==read("model/scan.json"),"first weights")
    second=read("model/scan-expanded.json")
    check(second==extended["trials"]["step-5"]["after"]["choice"],"second weights")
    guarded=extended["multiple"]["after"]["choice"]
    dropped=dict(guarded,register=0,cap=0)
    return {**{f"step-{i}":r for i,r in enumerate(original)},
            "saturated":guarded,"unlimited":second,"guards-removed":dropped}


def configurations():
    unique={}
    routes={}
    for name,x in maps().items():
        w,d=decode(x)
        line=" ".join(map(str,(*w,d,x.get("register",0))))
        routes[name]=unique.setdefault(line,name)
    methods={name:("inverse",s) for s,name in unique.items()}
    for arm in ("direct","adaptive","analytic","steps"):
        methods[arm]=(arm,"")
        routes[arm]=arm
    return methods,routes


def checked_run(exe,seed,k,name,method,weights):
    rng=int(sha256(f"{seed}/{name}/{k}".encode()).hexdigest()[:16],16)
    payload=f"{k} {method} {rng} {weights}\n"
    when=perf_counter()
    first=resource.getrusage(resource.RUSAGE_CHILDREN)
    child=subprocess.run([str(exe)],input=payload,text=True,capture_output=True,check=True)
    last=resource.getrusage(resource.RUSAGE_CHILDREN)
    seconds=last.ru_utime-first.ru_utime+last.ru_stime-first.ru_stime
    timing=dict(child_cpu=seconds,elapsed=perf_counter()-when)
    record=json.loads(child.stdout)
    check(record["k"]==k and record["method"]==method,"wrong trial")
    if method!="steps":
        check(record["work"]["attempts"]==MILESTONES[-1],"proposal budget")
    for elem in record["improvements"]+record["by_width"]+[record["best"]]:
        if elem is None:
            continue
        v=elem["primitive"]
        meta=derive(v,k)
        check(all(elem[t]==u for t,u in meta.items()),"wrong normalization")
        if method=="inverse":
            theory=maps()[name]
            q=elem["proposal"]
            y=reverse(decode(theory),q,k)
            check(y and list(primitive(y))==v,"weight lowering")
    return record,timing


def inputs(seed):
    check(len(seed)==40 and set(seed)<=set("0123456789abcdef"),"expected full revision")
    paths=["algofoundry/"+x+".py" for x in ("scan","scan_search","scan_hosts","distinguish",
                                             "interaction","hosts")]
    paths+=["kernels/scan_search.cpp","results/scan/training.json","results/scan-expanded/history.json",
            "model/scan.json","model/scan-expanded.json","docs/scan-target-plan.md","docs/scan-freeze.md"]
    return dict(seed=seed,files={x:sha256(Path(x).read_bytes()).hexdigest() for x in paths},
                orders=ORDERS,budget=MILESTONES,programs=maps(),routes=configurations()[1])


def run(exe,seed,out,timings,resume=False):
    when=perf_counter()
    begin=process_time()
    meta=inputs(seed)
    out.mkdir(exist_ok=resume,parents=True)
    if timings:
        timings.mkdir(exist_ok=resume,parents=True)
    if any(out.iterdir()):
        check(resume and (out/"inputs.json").exists(),"unverified inputs")
    save(out/"inputs.json",meta)
    methods,routes=configurations()
    stats={}
    for k in ORDERS:
        records={}
        for name,(method,weights) in methods.items():
            path=out/f"{k:02}-{name}.json"
            if path.exists():
                check(resume,"already completed")
                entry=read(path)
            else:
                entry,time=checked_run(exe,seed,k,name,method,weights)
                if timings:
                    save(timings/path.name,time)
                save(path,entry)
            check(entry["method"]==method and entry["k"]==k,"stale trial")
            records[name]=entry
        a=records[routes["unlimited"]]
        b=records["analytic"]
        check(dict(a,method="analytic")==b,"analytic control differs from learned inverse")
        values={key:records[arm]["best"] for key,arm in routes.items()}
        values["impulse"]=dict(derive([(-1)**i*comb(k,i) for i in range(k+1)],k),trial=1,proposal=[1])
        stats[k]=values
        print(k," ".join(f"{t}={v['cost'] if v else '-'}" for t,v in values.items()
                         if t in ("unlimited","saturated","adaptive","direct","steps","impulse")),flush=True)
    save(out/"summary.json",stats)
    if timings and not resume:
        save(timings/"driver.json",dict(cpu=process_time()-begin,elapsed=perf_counter()-when))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,default=Path("build/scan-search"))
    p.add_argument("--exe",type=Path,default=Path("build/scan_search"))
    p.add_argument("--seed",required=True)
    p.add_argument("--timings",type=Path)
    p.add_argument("--resume",action="store_true")
    args=p.parse_args()
    run(args.exe,args.seed,args.out,args.timings,args.resume)
