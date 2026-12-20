"""Verify filter certificates, frozen inputs, actions, and paired comparisons.

Independent of all trained package modules. Use noise.py alone when only
the mathematical minimum is needed.
"""
from collections import Counter,defaultdict
from fractions import Fraction as F
from math import gcd,comb,sqrt,log,log1p,isfinite
from statistics import mean,median
from pathlib import Path
from hashlib import sha256
import argparse
import json
import runpy
import numpy as np
from safetensors.numpy import load_file

proof=runpy.run_path(str(Path(__file__).with_name("noise.py")))
check=proof["check"]
FREEZE="135c1b6b1e43649138f56fa61fd373d31031bc40"
SEEDS=(101,211,307,401,503)
RULES=("mrv","mrv-span","span","corner","tail","spread","mrv-spread")
COST_LIMITS=dict(pairs=200000,sections=512,blends=16384)
KINDS=("learn-0","learn-256","learn-512","learn-768","repeat","last","flat",
       "broken","linear","blind","evolve","choice")
TIMED=RULES+("learn-0-101","learn-768-101","linear-101","blind-101","evolve-101")


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes())


def save(path,data):
    payload=(json.dumps(data,separators=(",",":"),sort_keys=True)+"\n").encode()
    if path.is_file():
        check(path.read_bytes()==payload,"archived report differs")
    else:
        path.write_bytes(payload)


def tasks():
    for tag,terms in (("forecast",[1]),("block",[1,2,3])):
        for k in range(5,18,3):
            for n in range(k+5,k+8):
                key=f"{tag}-{k:02}-{n:02}-"
                bits=sha256(f"{FREEZE}/{k}/{n}".encode()).digest()
                for kind in ("even","unequal"):
                    bounds=[] if kind=="even" else [8+bits[i]%9 for i in range(n+1)]
                    yield key+kind,dict(k=k,n=n,future=terms,noise=bounds,tolerance="1/100")


def manifest(root):
    ref=read(root/"section-panel/inputs.json")
    check(ref["seed"]==FREEZE and ref["cases"]==list(dict(tasks())) and
          ref["costs"]==COST_LIMITS and ref["timed"]==list(TIMED) and ref["reps"]==3,
          "experiment identity")
    deps={f"algofoundry/{n}.py" for n in ("signal","slices","slice_data","bit_budget","scan",
           "scan_search","section_model","section_trial","train_section","guard_runtime")}
    deps|={"model/section.json","model/section.safetensors","bench/section_milp.py",
           "docs/section-plan.md","docs/section-development.md","docs/section-freeze.md",
           "docs/forecast-law.md"}
    check({name:digest(name) for name in deps}==ref["files"],"source drift")
    for name,field,count in (("section-fit","fitted",46),("section-source","source",193)):
        db={f.name:digest(f) for f in (root/name).glob("*.json")}
        check(db==ref[field] and len(db)==count,"evidence differs")
    trained={}
    for seed in SEEDS:
        for kind in KINDS:
            if kind.startswith("learn-"):
                key,t=kind.split("-")
            else:
                key,t=kind,"768"
            d=read(root/"section-fit"/f"{key}-{seed}.json")
            check(d["mode"]==key and d["seed"]==seed and d["steps"]==256,"checkpoint label")
            trained[f"{kind}-{seed}"]=d["checkpoints"][t]
    check(set(ref["actors"])==set(trained)|set(RULES)|{"lookahead","memory"}
          and len(ref["actors"])==69,"incomplete panel")
    m=read("model/section.json")
    check(trained["learn-768-101"]==m["weights"] and digest("model/section.safetensors")==m["sha256"] and
          {k:a.tolist() for k,a in load_file("model/section.safetensors").items()}==m["weights"],
          "released tensors")
    return trained


def attributes(points,options,gain):
    # Options hold axis, integer bounds and fractional slacks.
    output=[]
    n=len(points)
    widths=[u-l+1 for j,l,u,_,_ in options]
    spans=[b+a for j,l,u,a,b in options]
    for i,(j,l,u,a,b) in enumerate(options):
        data=[(v[j+1]*gain-l*v[0])/v[0] for v in points]
        avg=sum(data)/n
        sd=sqrt(sum((x-avg)**2 for x in data)/n)
        half=(-a+b)/2
        first=min(max(0,int(half+.5)),u-l)
        low=sum(x<first for x in data)
        high=sum(x>first for x in data)
        span=spans[i]
        unit=max(span,1.e-12)
        output.append([log(widths[i])*.5,log(max(1.e-10,span))*.35,log(max(1.e-10,sd))*.35,
                       abs(avg-first)/unit*2,min(a,b-(u-l))/unit*2,max(a,b-(u-l))/unit*2,abs(half-first)/unit*2,
                       abs(half-avg)/unit*2,4*low*high/(n*n),(n-low-high)/n,4*sd/unit,
                       log1p(min(1.e6,abs(avg-round(avg))/max(sd,1.e-10))),
                       j/8.,2*abs(half-round(half)),log(n)/4.,len(options)/8.,
                       widths[i]==min(widths),span==min(spans)])
    return np.array(output)


def action(w,blind,x):
    if blind:
        x=x.copy()
        x[:,[12,16,17]]=0.
    signal=np.tanh(np.dot(x,w["matrix"])+w["bias"])
    scores=np.dot(x,w["direct"])+np.dot(signal,w["out"])
    return int(np.rint(scores*1.e7).argmax())


def intersect(points,j,t,gain,n,free,stats):
    positive=[]
    negative=[]
    keep=set()
    for v in points:
        offset=gain*v[j+1]-t*v[0]
        if not offset:
            keep.add(v)
        else:
            x=v[-n-1:]
            mask=sum(1<<i for i,w in enumerate(x) if w>0)
            neg=sum(1<<i for i,w in enumerate(x) if w<0)
            (positive if offset>0 else negative).append((abs(offset),v,mask,neg))
    stats["pairs"]+=len(positive)*len(negative)
    stats["sections"]+=1
    for a,u,s,t in positive:
        for b,v,i,h in negative:
            if s&h or i&t or (s|t|i|h).bit_count()>n-free+3:
                continue
            stats["blends"]+=1
            x=[b*l+a*r for l,r in zip(u,v)]
            den=gcd(*x)
            keep.add(tuple(z//den for z in x))
    check(keep,"lost vertex")
    stats["largest"]=max(stats["largest"],len(keep))
    return tuple(sorted(keep))


class Capped(Exception):
    pass


def follow(spec,points,reference):
    # Read only the axis sequence, recompute each rational section and every work counter.
    n=spec["n"]
    s=n-spec["k"]
    seen=iter(reference["trace"])
    stats=Counter()
    calls=[]

    def walk(rows,free,gain,labels):
        if any(stats[key]>=limit for key,limit in COST_LIMITS.items()):
            raise Capped
        stats["visited"]+=1
        opts=[]
        for j in free:
            stats["projections"]+=len(rows)
            vals=[F(v[j+1]*gain,v[0]) for v in rows]
            first,last=min(vals),max(vals)
            lo,hi=first.__ceil__(),last.__floor__()
            if hi<lo:
                stats["dead"]+=1
                return None
            opts.append((j,lo,hi,float(lo-first),float(last-lo)))
        current=next(seen)
        j=current[3]
        check(j in free,"invalid coordinate")
        choice=free.index(j)
        _,l,u,a,b=opts[choice]
        check(current==[gain,len(rows),list(free),j,l,u],"false choice list")
        if len(free)>1:
            stats["decisions"]+=1
            stats["comparisons"]+=len(free)
            calls.append((attributes(rows,opts,gain),choice))
        mid=(-a+b)/2.
        rest=tuple(i for i in free if i!=j)
        # Nearest integer, with ties rounded upward at the initial position.
        start=min(u,max(l,l+int(mid+.5)))
        step=1 if mid>=start-l else -1
        for d in range(0,1+max(u-start,start-l)):
            for val in ((start,) if d==0 else (start+d*step,start-d*step)):
                if val<l or val>u:
                    continue
                trial=labels.copy()
                trial[j]=val
                if not rest:
                    stats["terminal"]+=1
                    return gain.bit_length()-1,trial
                nxt=intersect(rows,j,val,gain,n,len(free),stats)
                got=walk(nxt,rest,gain,trial)
                if got is not None:
                    return got
        return None

    status="bit-limit"
    result=None
    try:
        for bits in range(81):
            result=walk(points,tuple(range(s)),1<<bits,[0]*s)
            if result is not None:
                status="success"
                break
    except Capped:
        status="cap"
    check(next(seen,None) is None and reference["status"]==status and
          all(stats[k]==v for k,v in reference["work"].items()) and
          all(reference["work"][k]==v for k,v in stats.items()),"counter or stop mismatch")
    if result is not None:
        check(result==(reference["result"]["bits"],reference["result"]["coordinates"]),
              "different final state")
    return calls


def check_signal(spec,result,real,bits):
    k,n=spec["k"],spec["n"]
    gain=2**bits
    x=result["x"]
    check(result["bits"]==bits and len(x)==n+1 and all(type(v) is int for v in x),
          "malformed submission")
    goal=proof["responses"](k,spec["future"])
    check(proof["legal_moments"](x,goal,gain),"invalid moments")
    w=spec["noise"] or [1]*(n+1)
    check(proof["apply"](w,map(abs,x))<=gain*F(101,100)*real,"excess noise")
    if "coordinates" in result:
        columns=proof["basis"](k,n)
        init=[0]*(n+1)
        for degree in range(k+1):
            factor=sum(comb(t+degree-1,degree) for t in spec["future"])
            for i in range(degree+1):
                init[i]+=gain*(-1)**i*comb(degree,i)*factor
        for c,col in zip(result["coordinates"],columns,strict=True):
            check(type(c) is int,"noninteger coordinate")
            init=[u+c*v for u,v in zip(init,col)]
        check(init==x,"reported coordinates differ")


def one_case(root,models,name,spec,certify):
    record=read(root/"section-panel"/(name+".json"))
    check(record["key"]==name and record["spec"]==spec and not record["errors"],
          "generation or threshold errors")
    geo=record["geometry"]
    real=F(geo["norm"])
    bits=record["bits"]
    check(F(geo["limit"])==F(101,100)*real and type(bits) is int,"limits")
    points=tuple(map(tuple,geo["vertices"]))
    n,k=spec["n"],spec["k"]
    w=spec["noise"] or [1]*(n+1)
    goal=proof["responses"](k,spec["future"])
    for v in points:
        x=v[-n-1:]
        check(v[0]>0 and proof["legal_moments"](x,goal,v[0]) and
              proof["apply"](w,map(abs,x))==v[0]*F(101,100)*real,"bad input vertex")
    nodes=0
    if certify:
        cert=read(root/"section-proofs"/(name+".json"))
        check(all(cert[k]==spec[k] for k in ("k","n","future","tolerance")) and
              cert["noise"]==w and F(cert["real"])==real and cert["bits"]==bits,"wrong certificate")
        nodes=proof["certificate"](cert)
    seen={}
    choices=complete=visits=0
    methods=record["methods"]
    check(set(methods)==set(models)|set(RULES)|{"memory","lookahead"},"missing solver")
    for label,row in methods.items():
        work=row["work"]
        check(row["expense"]==work["blends"]+work["sections"] and
              all(type(v) is int and v>=0 for v in work.values()),"charged work")
        if row["status"]=="success":
            check_signal(spec,row["result"],real,bits)
            complete+=1
        else:
            check(row["status"]=="cap" and row["result"] is None and
                  any(work[key]>=v for key,v in COST_LIMITS.items()),"misreported cap")
        if label=="lookahead":
            check(work["sections"]>=work["previews"]>=work["decisions"],"speculative work")
            continue
        token=tuple((a,b,tuple(c),d,e,f) for a,b,c,d,e,f in row["trace"])
        if token in seen:
            old,calls=seen[token]
            check(all(old[k]==row[k] for k in ("work","result","status")),"inconsistent cached path")
        else:
            calls=follow(spec,points,row)
            seen[token]=(row,calls)
        visits+=row["work"]["visited"]
        if label in models:
            blind=label.startswith("blind-")
            wgt=models[label]
            for x,j in calls:
                check(action(wgt,blind,x)==j,f"decision mismatch in {name}/{label}")
                choices+=1
    return dict(correct=complete,stopped=len(methods)-complete,
                neural=choices,paths=len(seen),visits=visits,nodes=nodes)


def verify(root,out,only,certify):
    models=manifest(root)
    audit={}
    counts=Counter()
    for name,spec in tasks():
        if only and not name.startswith(only):
            continue
        found=one_case(root,models,name,spec,certify)
        counts.update(found)
        audit[name]=found
        print(name,found,flush=True)
    check(audit,"no trials")
    print("Verified",len(audit),dict(counts))
    if out:
        check(certify and not only,"only a full certified replay can be archived")
        save(out,audit)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results"))
    p.add_argument("--out",type=Path)
    p.add_argument("--only",help="case prefix")
    p.add_argument("--actions-only",dest="certify",action="store_false")
    verify(**vars(p.parse_args()))
