"""Reconstruct both panels without importing the proposal or enumeration code.

Check spanning over the integers, re-enumerate in C++, replay all of the
saved mask trees, recompute neural actions from weights, and verify calls.
"""
from base64 import b64decode
from hashlib import sha256
from math import comb,factorial,gcd,prod,isfinite
from pathlib import Path
import argparse
import json
import runpy
import subprocess
import numpy as np

base=runpy.run_path(str(Path(__file__).with_name("scan_bound.py")))
test=base["test"]
det=base["determinant"]
normalize=base["normalize"]
check=base["check"]
read=base["support"]["read"]
FREEZE="ee4a05356934c3cabb4db85e0a542720f371d572"
SEEDS=(101,211,307,401,503)
NAMES=("learn","linear","repeat","last","broken","evolve","flat","synthetic","intact","structure")
CONTROLS=("plain","convex","joint","radial","orthogonal","gram","lobatto","smooth",
          "fw1","fw4","fw16","fw64","memory")
TIMED=("plain","learn-0-101","learn-1536-101","synthetic-101","radial","gram","smooth",
       "fw4","fw16","fw64","convex","joint")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def cap(k):
    # Distribute at most six excess powers among equal or shorter steps.
    def extras(left,longest):
        if left==0:
            yield []
        for t in range(1,min(left,longest)+1):
            for tail in extras(left-t,t):
                yield [t]+tail
    best=2**k+2*k
    for extra in range(1,7):
        for e in extras(extra,extra):
            factors=[1+j for j in e]+[1]*(k-len(e))
            v=base["support"]["reconstructed"]({"proposal":factors},"steps",k)
            best=min(best,normalize(v,k)["cost"])
    return best


def panel():
    for k in range(15,21):
        budget=cap(k)
        for r in range(k,k+7):
            yield f"graph-{k:02}-{r:02}-0",dict(family="graph",k=k,r=r,mass=budget-2*r,gain=0)
    for k in range(5,18,3):
        for a in range(1,4):
            v=[sum((-1)**j*comb(k,j)*comb(a,i-j) for j in range(i+1))
               for i in range(k+a+1)]
            m=sum(map(abs,v))
            for s in range(4,8):
                r=k+s
                width=prod(1+(m*r**j)//(2**(k+max(0,2*j-1))*factorial(j)) for j in range(s))
                if width<=2500000:
                    yield f"stencil-{k:02}-{r:02}-{2**a}",dict(family="stencil",k=k,r=r,
                                                             mass=m,gain=2**a)


def chart(task,data):
    k,r,c=task["k"],task["r"],task["gain"]
    n=r-k+(c==0)
    origin,cols=data
    check(len(cols)==n,"dimension")
    rows=[[test(i,r,j) for i in range(r+1)] for j in range(n)]
    change=[]
    for h,v in enumerate([origin]+cols,-1):
        check(len(v)==r+n+2 and all(type(t) is int and abs(t)<2**62 for t in v),"chart entry")
        x=v[n:-1]
        moments=[(-1)**j*sum(a*comb(i,j) for i,a in enumerate(x)) for j in range(r+1)]
        check(not any(moments[:k]),"insufficient multiplicity")
        if c:
            check(moments[k]==v[-1]==(c if h<0 else 0),"gain")
            converted=moments[k+1:]
        else:
            check(all((i*a)%r==0 for i,a in enumerate(x)),"wiring divisibility")
            factors=[r//gcd(r,j) for j in range(k,r+1)]
            check(all(a%b==0 for a,b in zip(moments[k:],factors)),"graph lattice")
            converted=[a//b for a,b in zip(moments[k:],factors)]
            check(v[-1]==converted[0],"leading coordinate")
        check(v[:n]==[sum(a*b for a,b in zip(x,row)) for row in rows],"chart measurements")
        if h<0:
            check(not any(converted),"unexpected origin")
        else:
            check(v[h]>0 and not any(v[:h]),"transformed column")
            change.append(converted)
    check(abs(det(change))==1,"columns miss integer vectors")
    return rows


def count(exe,task,table):
    offset,cols=table
    header=[int(task["gain"]==0),task["r"],len(cols),task["mass"]]
    payload="".join(" ".join(map(str,v))+"\n" for v in [header,offset,*cols])
    output=subprocess.run([str(exe)],input=payload,capture_output=True,text=True,check=True)
    lines=output.stdout.splitlines()
    n=len(cols)
    check(len(lines)>=n,"missing enumeration")
    layers=[np.fromstring(row,sep=" ",dtype=np.int64).reshape((-1,4)) for row in lines[:n]]
    rows=[list(map(int,line.split())) for line in lines[n:]]
    check(len(layers[0])==1,"root missing")
    for u,v in zip(layers,layers[1:]):
        check(int(u[:,0].sum())==len(v),"lost subtree")
    return layers,rows


def score(task,x):
    k,r,c=task["k"],task["r"],task["gain"]
    check(all(sum(b*i**j for i,b in enumerate(x))==0 for j in range(k)),"moment at origin")
    lead=sum(b*i**k for i,b in enumerate(x))
    check(lead and len(x)==r+1,"order")
    if c:
        check(lead==(-1)**k*factorial(k)*c,"incorrect derivative")
        return sum(map(abs,x))
    left=sum(i*b for i,b in enumerate(x) if b>0)
    right=sum((r-i)*b for i,b in enumerate(x) if b>0)
    check(all((i*b)%r==0 for i,b in enumerate(x)) and left%r==right%r==0,"invalid row")
    return 2*r+4*max(left,right)//r


def models(src):
    data={}
    for seed in SEEDS:
        for kind in NAMES:
            row=read(src/f"{kind}-{seed}.json")
            stages=(0,16,64,512,1024,1536) if kind=="learn" else (1536,)
            for t in stages:
                name=f"learn-{t}-{seed}" if kind=="learn" else f"{kind}-{seed}"
                params=row["checkpoints"][str(t)]
                data[name]={k:np.asarray(params[k]) for k in ("direct","in","out","gate")}
    return data


def neural(params,keys,points,m,scale):
    # An independent forward pass. No rejection is based on a float gap.
    d=keys.shape[1]
    signal=np.zeros((len(keys),6))
    signal[:,:d]=keys/(m*scale)
    gates=1+np.tanh(params["gate"][d-1])
    layer=np.tanh(np.dot(signal,params["in"]))*gates
    z=(np.dot(signal,params["direct"])+np.dot(layer,params["out"]))[:,:d]
    norm=np.maximum(1.e-15,abs(z).max(axis=1))
    w=np.rint(z*(255./norm[:,None])).astype(np.int64)
    check(np.max(abs(w))<=255 and m*scale*255*d<2**63,"integer bound")
    # The two sides each fit signed 64-bit separately. Strict only.
    a=np.abs(np.einsum("ij,ij->i",keys,w))
    b=m*np.max(np.abs(np.dot(w,points)),axis=1)
    return a>b


def metadata(task,table,layers):
    r,m=task["r"],task["mass"]
    prev=np.empty((1,0),dtype=np.int64)
    cache=[]
    for d,layer in enumerate(layers):
        if d:
            parent=np.repeat(np.arange(len(layers[d-1])),layers[d-1][:,0])
            prev=np.column_stack((prev[parent]*r,layer[:,1]))
        else:
            parent=np.zeros(1,dtype=np.int64)
        if d<2:
            cache.append((parent,None,None))
            continue
        points=np.array([[z*r**(d-j-1) for z in row] for j,row in enumerate(table[:d])],
                        dtype=np.int64)
        check(np.max(abs(points))<=r**(d-1) and np.max(abs(prev),initial=0)<=m*r**(d-1),
              "inconsistent support bound")
        cache.append((parent,prev,points))
    return cache


def masks(name,result,layers,cache,parents,task,weights):
    reached=np.array([True])
    trace=iter(result["layers"])
    tests=extra=verified=0
    check(len(result["visits"])==len(layers),"partial visits")
    for d,(index,x,g) in enumerate(cache):
        reached=reached[index]
        size=int(reached.sum())
        check(size==result["visits"][d],"wrong number of reachable prefixes")
        if d<2 or not size or name in ("plain","convex"):
            continue
        record=next(trace)
        data=b64decode(record["reject_bits"],validate=True)
        bits=np.unpackbits(np.frombuffer(data,dtype=np.uint8),bitorder="little")
        check(len(data)==(size+7)//8 and not bits[size:].any(),"unconsumed mask")
        reject=bits[:size].astype(bool)
        limit=2*int(name[2:])*size if name.startswith("fw") else 0
        check(record["depth"]==d and record["tried"]==size and
              record["rejected"]==int(reject.sum()) and 0<=record["extra"]<=limit,
              "mask count or support budget")
        check(0<=record["hits"]<=size and record["distances"]>=0,"retrieval accounting")
        if name!="memory":
            check(record["distances"]==record["hits"]==0,"unexpected retrieval")
        if weights is not None:
            decision=neural(weights,x[reached],g,task["mass"],task["r"]**(d-1))
            check(np.array_equal(decision,reject),f"network mask differs at {name} d={d}")
            verified+=size
        tests+=size
        extra+=record["extra"]
        survivors=np.flatnonzero(reached)
        reached[survivors[reject]]=False
    check(next(trace,None) is None and tests==result["proposals"] and extra==result["extra"],
          "extra trial actions")
    check(reached[parents].all(),"a successful parent was pruned")
    terminal=name in ("convex","joint")
    rows=layers[-1][reached]
    count=int(rows[:,2 if terminal else 0].sum())
    endpoints=int(rows[:,3].sum()) if terminal else 0
    check(count==result["leaves"] and endpoints==result["endpoints"] and
          count+endpoints==result["charged"],f"work count differs at {name}")
    return verified


def audit(exe,task,result,networks):
    check(task==result["task"],"different input")
    tests=chart(task,result["chart"])
    layers,good=count(exe,task,result["chart"])
    parents=np.array([p[0] for p in good],dtype=np.int64)
    programs=[p[1:] for p in good]
    check(programs==result["accepted"],"accepted output differs")
    check(not task["gain"] or programs,"missing feasible stencil")
    best=min(([score(task,x),x] for x in programs),default=None)
    check(best==result["best"],"different optimum")
    cache=metadata(task,tests,layers)
    methods=result["trials"]
    check(set(methods)==set(CONTROLS)|set(networks),"missing comparison")
    checked=0
    for name,res in methods.items():
        w=networks.get("learn-1536-101" if name=="joint" else name)
        checked+=masks(name,res,layers,cache,parents,task,w)
    check(methods["joint"]["layers"]==methods["learn-1536-101"]["layers"],"joint policy")
    return int(layers[-1][:,0].sum()),len(good),checked


def timing_check(name,folder,times):
    row=read(times/(name+".json"))
    tag=row["identity"]
    check(tag["task"]==name and tag["inputs"]==digest(folder/"inputs.json") and
          tag["record"]==digest(folder/(name+".json")),"unbound timing record")
    check(tag["runtime"]==read(times/"setup.json")["environment"],"timing environment")
    pools=tag["runtime"]["pools"]
    check(bool(pools) and all(p["threads"]==1 for p in pools),"thread count")
    runs=row["rows"]
    check(len(runs)==36,"incorrect repetitions")
    for i in range(3):
        expected=sorted(TIMED,key=lambda s:sha256(f"{FREEZE}/{name}/{i}/{s}".encode()).hexdigest())
        for method,run in zip(expected,runs[i*12:(i+1)*12],strict=True):
            check(method==run["name"] and run["round"]==i and
                  all(isfinite(run[field]) and run[field]>0 for field in ("cpu","elapsed")),
                  "timing order or value")


def manifest(folder,src,tasks):
    data=read(folder/"inputs.json")
    check(data["seed"]==FREEZE and data["cases"]==list(tasks) and len(tasks)==99,
          "unregistered panel")
    files={"algofoundry/"+name+".py" for name in
           ("guard","guard_runtime","guard_cases","guard_controls","guard_solver","guard_source",
            "guard_trial","train_guard","scan","scan_bound","scan_search")}
    files|={"docs/guard-plan.md","docs/guard-freeze.md","model/guard.json",
            "model/guard.safetensors","results/scan-bound.json"}
    check(data["files"]=={p:digest(Path(p)) for p in files},"freeze differs")
    check(data["fitted"]=={p.name:digest(p) for p in src.glob("*.json")} and
          len(data["fitted"])==52,"weights differ")
    timed=[name for name,t in tasks.items() if t["r"]-t["k"]==6 and t["gain"] in (0,2)]
    check(len(timed)==11 and data["timed"]==timed and tuple(data["panel"])==TIMED and
          data["rounds"]==3,"timed panel")
    return set(timed)


def verify(folder,src,exe,times=None,subset=None):
    tasks=dict(panel())
    timed=manifest(folder,src,tasks)
    networks=models(src)
    totals=[0,0,0]
    cases=0
    for name,task in tasks.items():
        if subset and not name.startswith(subset):
            continue
        record=read(folder/(name+".json"))
        values=audit(exe,task,record,networks)
        totals=[x+y for x,y in zip(totals,values)]
        cases+=1
        if times is not None and name in timed:
            timing_check(name,folder,times)
        print(name,*values,flush=True)
    check(cases and (subset or cases==99),"missing cases")
    print(cases,"cases,",totals[0],"leaves,",totals[1],"accepted,",totals[2],
          "neural decisions checked")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder",type=Path,default=Path("results/guard-panel"))
    p.add_argument("--src",type=Path,default=Path("results/guard-fit"))
    p.add_argument("--exe",type=Path,default=Path("build/guard_enumerate"))
    p.add_argument("--times",type=Path)
    p.add_argument("--subset")
    verify(**vars(p.parse_args()))
