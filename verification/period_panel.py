"""Independent audit of learned choices, lifts, curvature, order and cost."""
from base64 import b64decode
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from statistics import median
import argparse
import json
import subprocess
import zlib
import numpy as np
from safetensors.numpy import load_file

FREEZE="83b8a3d27267896101ee94ffd0c7a6b1f7aa4976"
SEEDS=(101,211,307,401,503)
PERIODS=(37,41,43,47,53,59,61,67)
MOVES=("random","square:0.25","square:0.5","square:0.75","square","square:1.25",
       "square:1.5","root:0.5","root:0.75","root","white:0.5","white")
FIXED=MOVES+("adaptive","exact","switch","uniform")
Q=2**31
I=np.int64


def check(condition,message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def write(path,obj):
    raw=(json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n").encode()
    if path.exists():
        check(path.read_bytes()==raw,"different content "+str(path))
    else:
        path.write_bytes(raw)


def rng(tag):
    return np.random.default_rng(int(sha256(tag.encode()).digest()[::-1].hex(),16))


def actions(w):
    features=np.array([[1.,b/4.,j/3.] for b in range(-2,10) for j in range(4)])
    hidden=np.tanh(np.matmul(features,w["input"]))
    logits=np.dot(hidden,w["out"])+w["bias"]
    z=np.exp(logits-logits.max(axis=1)[:,None])
    return z/z.sum(axis=1)[:,None]


def policies(src):
    table={}
    inverse={}
    for method in MOVES+("exact","switch","uniform"):
        if method=="switch":
            prob=np.tile(np.eye(12)[[4,3,3,0]],(12,1))
        elif method=="uniform":
            prob=np.full((48,12),1./12)
        else:
            idx=4 if method=="exact" else MOVES.index(method)
            prob=np.eye(12)[[idx]*48]
        table[method]=prob
    for seed in SEEDS:
        for kind in ("learn","flat","broken","last","repeat"):
            row=read(src/f"{kind}-{seed}.json")
            check(row["seed"]==seed and row["mode"]==kind and len(row["history"])==384,
                  "missing trial")
            count=np.zeros(48,dtype=I)
            for t,item in enumerate(row["history"]):
                p=item["p"]
                check(p in (11,13,17,19,23,29,31),"unknown training period")
                z=np.frombuffer(zlib.decompress(b64decode(item["decisions"],validate=True)),
                                dtype="<i2").reshape(12,2*p+1)
                used=(z>=0).sum(axis=1)
                check(int(used.sum())==item["work"] and np.all((z>=0)==
                      (np.arange(2*p+1)<used[:,None])) and z.max()<576 and z.min()>=-1,
                      "action stream")
                returns=np.asarray(item["reward"])
                valid=(returns>0)
                check(len(returns)==12 and item["success"]==int(valid.sum()) and
                      np.array_equal(returns,valid+(2*p-used)/(2*p)) and np.all(valid|(used==2*p)),
                      "return differs")
                count+=np.bincount(z[z>=0]//12,minlength=48)
            for step in (0,128,256,384) if kind=="learn" else (384,):
                label=f"learn-{step}-{seed}" if kind=="learn" else f"{kind}-{seed}"
                prob=actions(row["checkpoints"][str(step)])
                table[label]=prob
            if kind=="learn":
                table[f"static-{seed}"]=np.tile(np.average(prob,axis=0,weights=count),(48,1))
        inverse[f"inverse-{seed}"]=read(src/f"inverse-{seed}.json")["checkpoints"]["384"]
    model=read(Path("model/period.json"))
    weights=Path("model/period.safetensors")
    check(model["actions"]==list(MOVES) and model["weights"]==
          read(src/"learn-101.json")["checkpoints"]["384"]==
          {k:v.tolist() for k,v in load_file(weights).items()} and
          model["sha256"]==sha256(weights.read_bytes()).hexdigest(),"wrong release")
    return {key:np.rint(np.cumsum(prob,axis=1)*Q).astype(I) for key,prob in table.items()},inverse


def geometry(p,perm):
    h=p//2
    i=np.arange(p,dtype=I)
    j=np.arange(p,dtype=I)[:,None,None]
    # Construct legal representatives as sums of two bounded values.
    u=(j*perm+i[None,:,None])%p
    rows=u+(i-u)%p
    full=np.stack([np.sum((rows-np.roll(rows,-d,axis=-1))**2,axis=-1)
                   for d in range(1,h+1)],axis=-1)
    t=np.arange(1,h+1)
    base=t*(p-t)//2
    v,rem=np.divmod(full-2*p*base,2*p*p)
    check(not rem.any(),"bad integral lag")
    centered=v-v.mean(axis=1,keepdims=True)
    centered-=centered.mean(axis=2,keepdims=True)
    flat=centered.reshape(-1,h)
    spectrum,basis=np.linalg.eigh(flat.T@flat/(p*p))
    scale=spectrum[1:].mean()
    eig=spectrum[1:]/scale
    axes=basis[:,1:]/np.sqrt(2.*scale)
    # Compute the rational thresholds directly from sums and sums of squares.
    u=h*v-v.sum(axis=2,keepdims=True)
    tr=Fraction(int(p*(u*u).sum()-(u.sum(axis=1)**2).sum()),h*h*p**3)
    check(abs(float(tr)-sum(spectrum))<1.e-8,"trace")
    bins=[int(tr*2*h*Fraction(2)**j) for j in range(-2,9)]
    return rows,v[:,:,:-1]-v[:,:,-1:],base[:-1]-base[-1],bins,eig,axes


def compile_form(eig,axes,name=None,metric=None):
    forms=[]
    if metric is not None:
        for j in range(-2,10):
            z=np.column_stack((np.ones_like(eig),np.log(np.maximum(eig,1.e-6)),
                               np.full_like(eig,np.log(2.**j))))
            y=np.tanh(z@metric["encode"])
            scales=np.exp(3.*np.tanh((y@metric["decode"]+metric["bias"])/3.))
            forms.append(scales.T)
    else:
        key,_,penalty=name.partition(":")
        if key in ("square","random","adaptive"):
            scale=np.ones_like(eig)
        elif key=="root":
            scale=1/np.sqrt(eig)
        else:
            check(key=="white","unknown form")
            scale=1/eig
        forms.append((scale,scale*float(penalty or "1")))
    return np.array([[np.rint(((axes*a)@axes.T)[:-1,:-1]*(2**18)) for a in pair]
                     for pair in forms],dtype=I)


def verify_synthesis(p,rows):
    check(min(max(a)-min(a) for a in rows)==p-1,"missing consecutive row")
    check(len(rows)==p and all(len(a)==p and all(type(x) is int and x%p==i and 0<=x<=2*p-2
          for i,x in enumerate(a)) for a in rows),"bad residue")
    histogram=Counter()
    for a in rows:
        for i in range(1,p):
            histogram.update(abs(a[i]-a[j]) for j in range(i))
    check(sum(histogram.values())==(p*p*(p-1))//2 and max(histogram)<=2*p-2,"degree")
    data=[]
    for j in range(1,p//2+1):
        data.append([sum(n*((d if d%p==j else -d)**t) for d,n in histogram.items()
                         if d%p in (j,p-j)) for t in (0,1,2)])
    check(all(record==data[0] for record in data) and data[0][:2]==[p*p,0],
          "height or curvature mismatch")
    return {str(i):n for i,n in histogram.items()},dict(largest=max(histogram),
        order=sum(histogram.values()),span=sum(i*n for i,n in histogram.items()),peak_moments=data[0])


def inputs(key,p):
    tag=FREEZE+"/"+key
    deck=rng(tag+"/work")
    perm=np.arange(p,dtype=I)
    if key.startswith("permuted"):
        perm=rng(tag+"/permutation").permutation(perm)
    initial=deck.integers(0,p,size=(6,p),dtype=I)
    ranks=deck.integers(1,p*p,size=(6,3*p),dtype=I)
    ranks+=(ranks%p==0)
    offset=deck.integers(0,p*p,size=ranks.shape,dtype=I)
    tenure=deck.integers(1,6,size=ranks.shape,dtype=I)
    draws=rng(tag+"/draws").integers(Q,size=ranks.shape,dtype=I)
    return perm,initial,ranks,offset,tenure,draws


def success_examples(p,record,success,rows):
    check(bool(success)==bool(record["winners"]),"success not reflected in summary")
    if not success:
        return
    labels=set()
    for label in ("any","learn","learn-384-101","control"):
        match=[item for item in success if label=="any" or item[1]==label or
               (label=="control" and item[1] in FIXED) or
               (label=="learn" and item[1].startswith("learn-384-"))]
        if not match:
            continue
        length,actor,i=min(match)
        best=record["winners"][label]
        state=record["methods"][actor]["trials"][i]["final"]
        check((best["iterations"],best["name"],best["case"])==(length,actor,i) and
              best["intercepts"]==state and best["rows"]==rows[np.arange(p),state].tolist(),
              "selected trajectory differs")
        powers,info=verify_synthesis(p,best["rows"])
        check(powers==best["powers"] and info==best["moments"],"summary histogram")
        labels.add(label)
    check(labels==set(record["winners"]),"missing example class")


def check_case(file,key,p,tables,inverse,exe):
    from bisect import bisect_left,bisect_right
    record=read(file)
    perm,initial,ranks,offset,tenure,draws=inputs(key,p)
    check(record["start"]==initial.tolist() and record["permutation"]==perm.tolist()
          and record["key"]==key and record["p"]==p,"sampling differs")
    rows,v,base,bins,eig,axes=geometry(p,perm)
    moves=np.stack([compile_form(eig,axes,label)[0] for label in MOVES])
    exact=moves.copy()
    d=p//2-1
    exact[4]=np.eye(d,dtype=I)*(d+1)-1
    box=record["methods"]
    check(set(box)==set(tables)|set(inverse)|{"adaptive"} and len(box)==66,"missing method")
    payload=bytearray()
    def emit(x):
        payload.extend(np.asarray(x,dtype=I).tobytes())
    emit([p,len(box)])
    emit(v)
    emit(base)
    successes=[]
    length=0
    for name,result in box.items():
        indirect=name in inverse or name=="adaptive"
        if indirect:
            mat=compile_form(eig,axes,name=name,metric=inverse.get(name))
            compiled=mat
        else:
            mat=exact if name=="exact" else moves
            compiled=tables[name]
        check(sha256(compiled.tobytes()).hexdigest()==result["compiled"],
              f"compilation differs for {name}")
        limit=int(np.max(abs(v)))
        xmax=int(np.max(abs(base)))+p*limit
        check(16*d*d*int(abs(mat).max())*limit*(xmax+limit)<2**62,"rank overflow")
        emit(len(mat))
        emit(mat)
        used=set()
        check(len(result["trials"])==6,"number of starts")
        for i,job in enumerate(result["trials"]):
            state=initial[i].copy()
            path=job["path"]
            n=len(path)-1
            check(n==job["iterations"] and 0<=n<=3*p,"iteration budget")
            length+=n
            emit(state)
            emit(n)
            x=base+v[np.arange(p),state].sum(axis=0)
            running=None
            stuck=0
            for t,(energy,edit,eligible,code) in enumerate(path):
                val=(d+1)*int(x@x)-int(x.sum())**2
                check(val==energy,"residual energy")
                if running is None or energy<running:
                    running=energy
                    stuck=0
                else:
                    stuck+=1
                if t==n:
                    check((energy==0 or n==3*p) and [edit,eligible,code]==[-1]*3,"stop")
                    break
                check(energy>0 and 0<eligible<=(p-1)**2 and p<=edit<p*p,"invalid edit")
                bucket=bisect_left(bins,energy)
                if indirect:
                    action=0 if name=="adaptive" else bucket
                    check(code==action,"direct action")
                    kick=int(name=="adaptive" and stuck>=5 and (stuck-5)%6==0)
                else:
                    row=4*bucket+min(3,stuck if stuck<3 else 2 if stuck<5 else 3)
                    action=bisect_right(tables[name][row],draws[i,t])
                    check(code==12*row+action,"feedback action")
                    kick=int(action==0)
                used.add(action)
                emit([edit,eligible,action,kick,ranks[i,t],offset[i,t],
                      tenure[i,t] if name=="adaptive" else 2])
                a,b=divmod(edit,p)
                x+=v[a,b]-v[a,state[a]]
                state[a]=b
            check(job["final"]==state.tolist() and job["minimum"]==running and
                  job["success"] is bool(running==0),"final state")
            if running==0:
                successes.append((n,name,i))
                verify_synthesis(p,rows[np.arange(p),state].tolist())
        check(len(used)==result["matrices"],"number of used forms")
    success_examples(p,record,successes,rows)
    if exe is not None:
        child=subprocess.run([str(exe)],input=payload,capture_output=True,check=True)
        calls,candidates=map(int,child.stdout.split())
        check(calls==length and candidates==length*(p-1)**2,"candidate count")
    return dict(success=len(successes),iterations=length,proposals=length*(p-1)**2)


def audit(src,folder,exe,out,only):
    cases=[f"{family}-{p}" for p in PERIODS for family in ("affine","permuted")]
    info=read(folder/"inputs.json")
    check(info["seed"]==FREEZE and info["inputs"]==cases and info["multiple"]==3 and
          info["starts"]==6,"panel")
    expected={"algofoundry/"+v+".py" for v in ("periodic","period_search","period_trial",
              "period_fit","train_period","period_rl","period_policy","scan","scan_search")}
    expected|={"kernels/period.cpp","model/period.safetensors","model/period.json",
               "docs/periodic-plan.md","docs/period-freeze.md"}
    check(info["files"]=={v:sha256(Path(v).read_bytes()).hexdigest() for v in expected} and
          info["fitted"]=={v.name:sha256(v.read_bytes()).hexdigest() for v in src.glob("*.json")}
          and len(info["fitted"])==31,"frozen dependencies")
    tables,inverse=policies(src)
    check(set(info["methods"])==set(tables)|set(inverse)|{"adaptive"},"frozen actors")
    results={}
    for key in cases:
        if only and key!=only:
            continue
        p=int(key.split("-")[-1])
        results[key]=check_case(folder/(key+".json"),key,p,tables,inverse,exe)
        print(key,results[key],flush=True)
    check(results,"no cases")
    if out:
        check(not only and exe is not None,"full verification required")
        write(out,results)
    print("total",sum(v["proposals"] for v in results.values()),"proposals,",
          sum(v["success"] for v in results.values()),"certified trajectories")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--src",type=Path,default=Path("results/period-fit"))
    p.add_argument("--folder",type=Path,default=Path("results/period-panel"))
    p.add_argument("--exe",type=Path,default=Path("build/period_ranks"))
    p.add_argument("--out",type=Path)
    p.add_argument("--only")
    audit(**vars(p.parse_args()))
