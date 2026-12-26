"""Prospective transfer of certified rules to two real data workloads.

No source rows, thresholds derived from endpoints, or problem identifiers
are passed to the readouts. Write all decisions before pricing endpoints.
"""
from argparse import ArgumentParser
from collections import defaultdict
from fractions import Fraction as F
from hashlib import sha256,shake_256
from pathlib import Path

from algofoundry.blend import Blend
from algofoundry.convex import readings,require
from algofoundry.screen import Gate,Input,canonical,secants,train
from algofoundry.scan_search import read,save
from algofoundry.train_correction import clock,duration

SOURCE=Path("examples/line")
DIGITS="6ebb3d2fee246a4e99363262ddf8a00a3c41bee6014c373ed9d9216ba7f651b8"
AIR="10ee06e6cfb27dae6b44213d421d217012fb1f9b697592e73a4e4016b52d425f"
SCHEDULE=("unit","double")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def digits(x):
    """L1 change plus anisotropic total variation after a median move."""
    require(len(x)==64 and all(0<=a<=16 for a in x),"image input")
    def pixel(r,c):
        return x[8*min(7,max(0,r))+min(7,max(0,c))]
    motion=[]
    for i,a in enumerate(x):
        r,c=divmod(i,8)
        data=[pixel(r+u,c+v) for u in (-1,0,1) for v in (-1,0,1)]
        motion.append(sorted(data)[4]-a)
    z=[0]*64
    d=motion.copy()
    for i in range(64):
        for stride,live in ((1,i%8<7),(8,i<56)):
            if live:
                z.append(x[i]-x[i+stride])
                d.append(motion[i]-motion[i+stride])
    return tuple(z),tuple(d)


def pressure(series):
    """Move a constant prediction toward an integer least squares trend."""
    obs=[t[1] for t in sorted(series,key=lambda v:v[0])]
    n=len(obs)
    center=round(F(sum(obs),n))
    z=tuple(a-center for a in obs)
    x=[2*i-n+1 for i in range(n)]
    slope=round(F(sum(v*u for v,u in zip(z,x,strict=True)),sum(v*v for v in x))) if n>1 else 0
    return z,tuple(-a*slope for a in x)


def corpus(root=SOURCE):
    a,b=root/"digits.csv",root/"airfoil.tsv"
    require(digest(a)==DIGITS and digest(b)==AIR,"data changed")
    points=a.read_text().splitlines()
    require(len(points)==1797,"image count")
    for i,row in enumerate(points):
        v=list(map(int,row.split(",")))
        require(len(v)==65,"image shape")
        yield f"digits-{i:04}",digits(v[:-1])
    bins=defaultdict(list)
    rows=b.read_text().splitlines()
    require(len(rows)==1503,"airfoil count")
    for row in rows:
        f,*attrs,y=map(F,row.split())
        require(len(attrs)==4 and (1000*y).denominator==1,"spectrum scale")
        bins[tuple(attrs)].append((f,int(1000*y)))
    require(len(bins)==106,"spectrum count")
    for i,key in enumerate(sorted(bins)):
        yield f"air-{i:03}",pressure(bins[key])


def examples():
    for x in (list(range(8))*8,[0]*64,[16 if j%7==0 else 0 for j in range(64)]):
        yield digits(x)
    for z in ([10],[0,0,0],[1,5,9,2],[8,10,4,15,13]):
        yield pressure(list(enumerate(z)))


def control():
    """A size-matched generic teacher of 2160 absolute-value objectives."""
    sample=[]
    for j in range(2160):
        buf=shake_256(f"line-teacher-{j}".encode()).digest(25)
        k=1+buf[0]%8
        z=[(int.from_bytes(buf[1+2*i:3+2*i],"big")%401)-200 for i in range(k)]
        e=[100]*k
        w=[1+buf[17+i]%4 for i in range(k)]
        base=sum(a*abs(t) for a,t in zip(w,z))
        price=sum(a*abs(t+100) for a,t in zip(w,z))
        sample.append((Input(readings(z,e,w),100,base-1),price))
    return train(sample,2)


def roster(synthetic):
    models={"secants":Gate(secants()),"envelope":Gate(canonical()),"synthetic":synthetic}
    for j in range(1,6):
        weight=read(f"results/blend/stage-{j}.json")["model"]
        models[f"blend-{j}"]=Blend.load(weight)
        for k in (1,2,3):
            raw=read(f"results/screen/fits/stage-{j}-k{k}.json")["model"]
            models[f"k{k}-{j}"]=Gate.load(raw)
    require(models["k2-5"]==Gate.load(read("model/screen.json")) and
            models["blend-5"]==Blend.load(read("model/blend.json")),"wrong published policy")
    return models


def observe(line):
    z,d=line
    k=sum(map(abs,z))-1
    return Input(readings(z,d,(1,)*len(z)),100,k)


def price(line):
    z,d=line
    return sum(abs(a+b) for a,b in zip(z,d,strict=True))


def doubled(line):
    return line[0],tuple(2*v for v in line[1])


def propose(lines,methods):
    """The only per-instance fields the model sees are scalar observations."""
    votes={}
    times={}
    for i,(key,original) in enumerate(lines):
        model_list=list(methods)
        for k,tag in enumerate(SCHEDULE):
            line=original if k==0 else doubled(original)
            name=key+"-"+tag
            mark=clock()
            features=observe(line)
            times[name]={"observe":duration(mark)}
            ix=(2*i+k)%len(methods)
            order=model_list[ix:]+model_list[:ix]
            votes[name]={}
            for mode in order:
                start=clock()
                y,steps=methods[mode].evaluate(features)
                times[name][mode]=duration(start)
                votes[name][mode]=[y,steps]
    return votes,times


def run(out,timing,fixture=False):
    out.mkdir(parents=True,exist_ok=False)
    tick=clock()
    generic,logs=control()
    cost={"teacher":duration(tick)}
    mark=clock()
    methods=roster(generic)
    cost["models"]=duration(mark)
    save(out/"control.json",dict(history=logs,model=generic.export()))
    mark=clock()
    if not fixture:
        lines=list(corpus())
    else:
        lines=[(f"check-{i}",v) for i,v in enumerate(examples())]
    cost["inputs"]=duration(mark)
    predictions,cost["calls"]=propose(lines,methods)
    save(out/"votes.json",predictions)
    # This phase checks every prediction, including all abstentions.
    actual={}
    for key,line in lines:
        for tag,candidate in zip(SCHEDULE,[line,doubled(line)],strict=True):
            name=key+"-"+tag
            base=sum(map(abs,line[0]))
            mark=clock()
            f=price(candidate)
            cost["calls"][name]["reference"]=duration(mark)
            for label,(decision,n) in predictions[name].items():
                require(1<=n<=len(methods[label].rows),"invalid budget")
                require(decision is None or decision==(f<base),"incorrect decision")
            actual[name]=[base,f]
    save(out/"endpoints.json",actual)
    save(timing,cost)
    print(len(predictions),"lines and",len(methods),"policies verified",flush=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    p.add_argument("--fixture",action="store_true")
    run(**vars(p.parse_args()))
