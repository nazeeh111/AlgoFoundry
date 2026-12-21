"""Rebuild the locked width schedule and check every compressed certificate."""
from hashlib import sha256,shake_256
from math import isfinite
from pathlib import Path
import argparse
import json
import runpy

HERE=Path(__file__).parent
wide=runpy.run_path(str(HERE/"wide.py"))
bridge=runpy.run_path(str(HERE/"wide_finite.py"))
check=wide["check"]
bands=[16,20,24,32,40,64,96,128,192,256,512,1024]
seed="d7a63e2e9641610fda544484c55970792035a026"


def read(p):
    return json.loads(p.read_bytes())


def run(folder,clocks,out):
    task=read(folder/"inputs.json")
    check(task["seed"]==seed and task["bands"]==bands and task["blocks"]==256,"protocol")
    check(all(sha256(Path(p).read_bytes()).hexdigest()==v for p,v in task["sources"].items()),
          "study code changed")
    if clocks:
        check(task==read(clocks/"inputs.json"),"different clocks")
    report=dict(bands=[],exact=0,upper=0,finite=[],overlap=[],timings={})
    seen={"inputs.json"}

    def load(stem):
        path=folder/(stem+".json")
        seen.add(path.name)
        if clocks:
            item=read(clocks/path.name)
            check(item["digest"]==sha256(path.read_bytes()).hexdigest() and
                  all(isfinite(item[k]) and item[k]>=0 for k in ("cpu","wall")),"clock drift")
            report["timings"][stem]={k:item[k] for k in ("cpu","wall")}
        return read(path)

    for r in range(12,16):
        d=load(f"finite-{r}")
        check(d["width"]==3*2**r+4 and d["bits"]==(5*r+1)//2+4,"wrong progression")
        report["finite"].append(bridge["verify"](d))

    for r in bands:
        d=load(f"band-{r}")
        check(d["exponent"]==r and len(d["rows"])==256,"band")
        valid=[]
        depths=[]
        for j,row in enumerate(d["rows"]):
            label="/".join([seed,"wide",str(r),str(j)]).encode()
            off=int(shake_256(label).hexdigest(-(-r//8)),16)&(2**(r-8)-1)
            width=((256+j)<<(r-8))+off+4
            check(row["width"]==width,"width")
            status=wide["verify"](dict(row,proof=d["proof"]))
            check(status in ("exact","upper"),"no constructible upper bound")
            if status=="exact":
                valid.append(row)
            report[status]+=1
            depths.append(row["upper"])
        report["bands"].append(dict(exponent=r,exact=len(valid),upper=256-len(valid),
                                     low=min(depths),high=max(depths)))
        print(r,len(valid),min(depths),max(depths),flush=True)
        if r==16:
            for j in range(4):
                rec=load(f"overlap-{j}")
                v=valid[j]
                check(rec["width"]==v["width"] and rec["bits"]==v["minimum"] and
                      rec["integer"]==v["integer"],"different overlap filter")
                report["overlap"].append(bridge["verify"](rec))
    check(seen=={p.name for p in folder.glob("*.json")} and
          (not clocks or seen=={p.name for p in clocks.glob("*.json")}),"inventory")
    serial=(json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
    if out.exists():
        check(out.read_bytes()==serial,"different wide report")
    else:
        with out.open("xb") as f:
            f.write(serial)
    print(report["exact"],"exact,",report["upper"],"upper bounds only")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder",type=Path,required=True)
    p.add_argument("--clocks",type=Path)
    p.add_argument("--out",type=Path,required=True)
    run(**vars(p.parse_args()))
