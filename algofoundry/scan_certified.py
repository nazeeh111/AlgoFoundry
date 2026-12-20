"""Build the extra graph pairs discovered outside the frozen coefficient box."""
from pathlib import Path
from time import process_time,perf_counter
import argparse
from .scan_hosts import case
from .scan_search import read,save


def run(file,out,cost):
    data=read(file)
    out.mkdir(exist_ok=False,parents=True)
    report={}
    for k,entry in sorted(data["entries"].items(),key=lambda x:int(x[0])):
        if entry["best"]["cost"]>=entry["limit"]:
            continue
        v=entry["best"]
        for m in (1,2,3):
            key=f"{int(k):02}-exact-{m}"
            t0,clock=process_time(),perf_counter()
            record=case(v,int(k),m)
            report[key]=dict(cpu=process_time()-t0,elapsed=perf_counter()-clock)
            save(out/(key+".json"),record)
            print(key,v["cost"],record["graphs"][0]["stats"]["n"],record["order"],flush=True)
    if cost:
        save(cost,report)


if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--file",type=Path,default=Path("results/scan-bound.json"))
    a.add_argument("--out",type=Path,default=Path("build/scan-certified"))
    a.add_argument("--cost",type=Path)
    options=a.parse_args()
    run(options.file,options.out,options.cost)
