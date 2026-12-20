"""Check bit thresholds with all real bases and an independent rectangular search."""
from fractions import Fraction as F
from math import factorial,comb,ceil,floor,prod
from pathlib import Path
import argparse
import json
import resource
import runpy
import subprocess
from time import perf_counter,process_time

verify_real=runpy.run_path(str(Path(__file__).with_name("stencil.py")))["verify_real"]
PLAN="5289a561eda3af0afb3407eb95fc8c2e48d16a87"


def check(ok,why):
    if not ok:
        raise ValueError(why)


def raw(k,r,c,u):
    # Multiply (1-z)^k [C + (1-z) sum u_j(1+z)^j] directly.
    q=[sum(comb(j,i)*v for j,v in enumerate(u)) for i in range(r-k)]+[0]
    h=[a-b for a,b in zip(q,[0]+q)]
    h[0]+=c
    return [sum((-1)**j*comb(k,j)*h[i-j] for j in range(min(i,k)+1)
                if i-j<len(h)) for i in range(r+1)]


def polynomial(k,r,c,x):
    check(len(x)==r+1 and all(type(v) is int for v in x),"coefficient type")
    check([sum(a*i**j for i,a in enumerate(x)) for j in range(k+1)]
          ==[0]*k+[(-1)**k*c*factorial(k)],"wrong moment")


def outward(a,b):
    return sum((x-y if x>0 else y-x if x<0 else abs(y)) for x,y in zip(a,b))


def verify_geometry(data,real):
    k,r=data["k"],data["r"]
    n=r-k
    limit=F(101,100)*verify_real(real,k,r)
    check(F(data["limit"])==limit and F(data["real"])*101==100*limit,"wrong budget")
    spans={tuple(sorted(row+[i])) for row in data["near"] for i in range(r+1) if i not in row}
    check(len(spans)==data["lines"],"incorrect interval count")
    signals=[]
    coordinates=[]
    for point in data["points"]:
        check(len(point)==1+n+r+1 and all(type(v) is int for v in point) and point[0]>0,
              "vertex dimensions")
        c,u,x=point[0],point[1:n+1],point[n+1:]
        check(raw(k,r,c,u)==x,"incorrect vertex chart")
        polynomial(k,r,c,x)
        check(sum(map(abs,x))==limit*c,"vertex off boundary")
        signals.append([F(a,c) for a in x])
        coordinates.append([F(a,c) for a in u])
    covered=set()
    for support in spans:
        # Certify both endpoints by their strict outward one-sided derivatives.
        indexes=[j for j,x in enumerate(signals) if all(not a or i in support for i,a in enumerate(x))]
        check(len(indexes)==2,"missing or duplicated endpoint")
        a,b=[signals[j] for j in indexes]
        check(outward(a,b)>0 and outward(b,a)>0,"not an extreme point")
        covered.update(indexes)
    check(covered==set(range(len(signals))),"extraneous vertex")
    ranges=[(min(v),max(v)) for v in zip(*coordinates)]
    for bits,trial in enumerate(data["trials"]):
        g=2**bits
        box=[[ceil(lo*g),floor(hi*g)] for lo,hi in ranges]
        check(trial["bits"]==bits and trial["box"]==box,"wrong coordinate extent")
        check(trial["rectangle"]==prod(max(0,b-a+1) for a,b in box),"rectangle size")
        check(bool(trial["found"])==(bits+1==len(data["trials"])),"not a threshold")
    final=data["trials"][-1]
    gain=2**final["bits"]
    found=final["found"]
    x=found["x"]
    check(len(found["coordinates"])==n and all(type(u) is int for u in found["coordinates"])
          and raw(k,r,gain,found["coordinates"])==x,"wrong final chart")
    polynomial(k,r,gain,x)
    check(sum(map(abs,x))<=limit*gain,"noise higher than threshold")
    return limit


def check_one(data,real,executable):
    k,r=data["k"],data["r"]
    limit=verify_geometry(data,real)
    previous=data["trials"][-2]
    gain=1<<previous["bits"]
    cap=floor(limit*factorial(r)/factorial(k))
    payload=f"{k} {r} {cap} {gain} {floor(limit*gain)}\n"+"".join(
        f"{l} {u}\n" for l,u in previous["box"])
    proc=subprocess.run([str(executable)],text=True,capture_output=True,input=payload,check=True)
    rows=proc.stdout.splitlines()
    sets,leaves,ok=map(int,rows[-1].split()[1:])
    check(rows[-1].startswith("COUNT ") and sets==comb(r+1,k+1),"incomplete support census")
    check(all(x.startswith("S ") for x in rows[:-1]),"unrecognized support record")
    near=sorted([list(map(int,line.split()[1:])) for line in rows[:-1]])
    check(data["near"]==near,"not all qualifying real supports were enumerated")
    check(leaves==previous["rectangle"] and ok==0,"lower bit count feasible or search incomplete")
    return dict(supports=sets,leaves=leaves,feasible=ok)


def verify(folder,exe,out=None,cost=None):
    refs=json.loads(Path("results/real-stencils.json").read_bytes())["real_certificates"]
    summary=json.loads((folder/"summary.json").read_bytes())
    check(len(refs)==20 and set(refs)==set(summary["cases"]) and summary["plan"]==PLAN
          and summary["limit"]=="101/100","wrong reference set")
    results={}
    prices={}
    for k,r in sorted(tuple(map(int,id_.split("-"))) for id_ in refs):
        cpu,wall=process_time(),perf_counter()
        start=resource.getrusage(resource.RUSAGE_CHILDREN)
        name=f"{k}-{r}"
        data=json.loads((folder/f"{k:02}-{r:02}.json").read_bytes())
        check(data["k"]==k and data["r"]==r,"grid")
        witness=check_one(data,refs[name],exe)
        meta=summary["cases"][name]
        check(meta["bits"]==len(data["trials"])-1 and
              meta["norm"]==sum(map(abs,data["trials"][-1]["found"]["x"])) and
              meta["previous"]==witness["leaves"],"summary differs")
        results[name]=witness
        finish=resource.getrusage(resource.RUSAGE_CHILDREN)
        prices[name]=dict(cpu=process_time()-cpu,elapsed=perf_counter()-wall,
                          child_cpu=finish.ru_utime+finish.ru_stime-start.ru_utime-start.ru_stime)
        print(name,meta["bits"],witness,flush=True)
    for path,obj in ((out,results),(cost,prices)):
        if path:
            payload=(json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n").encode()
            if path.exists():
                check(path.read_bytes()==payload,"stored audit differs")
            else:
                path.write_bytes(payload)
    print("Verified all 20 thresholds",sum(v["supports"] for v in results.values()),
          "supports and",sum(v["leaves"] for v in results.values()),"integer candidates")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder",type=Path,default=Path("results/bits"))
    p.add_argument("--exe",type=Path,default=Path("build/bit_brute"))
    p.add_argument("--out",type=Path)
    p.add_argument("--cost",type=Path)
    verify(**vars(p.parse_args()))
