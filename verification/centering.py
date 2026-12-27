"""Independent path verification for learned translations of a filter chart.

Build the physical equations from the stored input, the continuous
primal/dual certificates and rational sensitivities. The reader propagates
piecewise constant surviving prefixes one layer at a time. It splits on
all pairwise score crossings and merges equivalent states before advancing.
It imports neither the designer's beam nor its fitting implementation.
"""
from argparse import ArgumentParser
from fractions import Fraction as F
from hashlib import sha256
from itertools import combinations
from math import gcd,isqrt
from operator import mul
from pathlib import Path
import json
import runpy

s = runpy.run_path(str(Path(__file__).with_name("signed_study.py")))
f = s["v"]
marg = f["marg"]
old = marg["old"]
check, read = s["check"],s["read"]
UNIT = 32768
MODES = ("incident","dual")


def raw(doc):
    return (json.dumps(doc,sort_keys=True,separators=(",",":"))+"\n").encode()


def token(row):
    return sha256(raw(row)[:-1]).hexdigest()


def proof(key):
    name=key+".json"
    if key.split("-")[0] in ("heat","aperture"):
        row = read(Path("results/fields/cases")/name)
        doc = dict(row["reference"],spec=row["spec"])
        return doc,f["phys"]["system"](doc["spec"])
    doc = read(Path("results/signed/reference")/name)["proof"]
    return doc,s["s"]["system"](doc["spec"])


def descriptor(root):
    values = []
    for i,m in enumerate(root.M):
        r = isqrt((10**12*m[i])//root.scale)
        check(r*r*root.scale<=10**12*m[i]<(r+1)**2*root.scale,"invalid quantization")
        values.append(r)
    n = len(values)
    # Pairwise differences instead of a difference of moments.
    variance = sum((a-b)**2 for a,b in combinations(values,2))
    return dict(mean=sum(values)//n,smallest=min(values),largest=max(values),
                spread=isqrt(variance//(n*n)))


def dual_lifts(H,weights,dual):
    penalty = [max(F(w*w,100),w*w-g*g) for w,g in zip(weights,dual,strict=True)]
    V = old["inverse"]([[sum(x*y*c for x,y,c in zip(i,j,penalty,strict=True))
                       for i in zip(*H)] for j in zip(*H)])
    ids = list(range(len(V)))
    steps = []
    while ids:
        j = min(ids,key=lambda k:(V[k][k],k))
        scale = V[j][j]
        check(scale>0,"non-positive scale")
        lift = {i:V[i][j]/scale for i in ids}
        ids.remove(j)
        for i in ids:
            for k in ids:
                V[i][k] -= scale*lift[i]*lift[k]
        steps.append((j,tuple(ids),lift))
    return steps


def templates(doc,world,kind,unit=UNIT):
    """Compute projected coordinate matrices, then interpolate adjacent
    projections. Reduction by a common gcd is optional throughout."""
    b,H,w,_,_,root,mean,_,_,original,_ = world
    steps = original if kind=="incident" else dual_lifts(H,w,list(map(F,doc["dual"])))
    size = len(steps)
    gain = 1<<doc["bits"]
    center = [gain*F(q) for q in doc["row"][-size:]]
    values = [*center,*[(m-x)/unit for m,x in zip(mean,center,strict=True)]]
    nums,D = old["integers"](values)
    rows = [[nums[i],nums[size+i]] for i in range(size)]
    states = []
    axes = []
    for j,ids,lift,*_ in steps:
        axes.append(j)
        u,den = old["integers"]([lift.get(i,F(0)) for i in range(size)])
        new = [[v*den-u[i]*r for v,r in zip(row,rows[j],strict=True)]+[D*u[i]]
               for i,row in enumerate(rows)]
        states.append((rows,D))
        D *= den
        div = gcd(D,*(z for row in new for z in row))
        rows = [[z//div for z in row] for row in new]
        D //= div
    states.append((rows,D))
    centers = [(table[k],scale) for (table,scale),k in zip(states[:-1],axes,strict=True)]
    price = []
    for j in range(size-1):
        left,ld = states[j+1]
        right,rd = states[j+2]
        # Physical forecast = 1/4 of the current projection and 3/4
        # of the projection fixing the following coefficient as well.
        common = gcd(ld,rd)
        mult1,mult2 = rd//common,3*(ld//common)
        scale = ld*mult1*4
        vars = [[mult1*x+mult2*y for x,y in zip(a+[0],q,strict=True)]
                for a,q in zip(left,right,strict=True)]
        vectors = list(zip(*vars))
        terms = []
        for row,y,factor in zip(H,b,w,strict=True):
            mask = [(i,a) for i,a in enumerate(row) if a]
            coeffs = [factor*sum(a*col[i] for i,a in mask) for col in vectors]
            coeffs[0]+=scale*gain*y*factor
            if any(coeffs):
                terms.append(tuple(coeffs))
        price.append(terms)
    return axes,centers,price


def line(coeffs,prefix):
    check(len(coeffs)==len(prefix)+2,"prefix width")
    return coeffs[0]+sum(map(mul,coeffs[2:],prefix)),coeffs[1]


def rounding_events(cuts,lo,hi,a,b,d):
    """Half-integer boundaries include every change of the two choices."""
    if b==0 or lo==hi:
        return
    if b<0:
        a,b = -a,-b
    for k in range((2*(a+b*lo))//d,(2*(a+b*hi))//d+1):
        p = (k*d-2*a)//(2*b)
        cuts.update(q for q in (p,p+1) if lo<q<=hi)


def divide(lo,hi,cuts):
    start = lo
    for i in sorted(cuts):
        if start<i<=hi:
            yield start,i-1
            start = i
    yield start,hi


def zero(cuts,lo,hi,a,b):
    if b:
        p = -a//b
        if lo<p<=hi:
            cuts.add(p)
        if lo<p+1<=hi:
            cuts.add(p+1)


def follow(bounds,parent,layer,geometry):
    """Split a parent interval at every source of a discontinuity."""
    lo,hi = bounds
    axes,centers,price = geometry
    v,d = centers[layer]
    nxt,q = centers[layer+1]
    last = layer+2==len(axes)
    cuts = set()
    initial = []
    for path,z in parent:
        a,b = line(v,z)
        rounding_events(cuts,lo,hi,a,b,d)
        initial.append((path,z,a,b))
    for low,high in divide(lo,hi,cuts):
        second = set()
        kids = []
        for path,z,a,b in initial:
            val = F(a+low*b,d)
            t = round(val)
            for bit,choice in enumerate((t,t+1 if val>=t else t-1)):
                suffix = (*z,choice)
                c,r = line(nxt,suffix)
                rounding_events(second,low,high,c,r,q)
                kids.append((path+str(bit),suffix,c,r))
        for left,right in divide(low,high,second):
            third = set()
            spans = []
            for path,z,c,r in kids:
                end = round(F(c+r*left,q))
                lines = [line(t,(*z,end)) for t in price[layer]]
                for a,b in lines:
                    zero(third,left,right,a,b)
                spans.append((path,z,end,lines))
            for lower,upper in divide(left,right,third):
                crossing = set()
                scores = []
                for path,z,end,lines in spans:
                    points = [sum(abs(a+b*t) for a,b in lines) for t in (lower,upper)]
                    delta = 0 if lower==upper else (points[1]-points[0])//(upper-lower)
                    start = points[0]-lower*delta
                    check(start+delta*upper==points[1],"fractional forecast slope")
                    scores.append((start,delta,path,z,end))
                for (a,b,*_),(c,r,*_) in combinations(scores,2):
                    zero(crossing,lower,upper,a-c,b-r)
                for low1,high1 in divide(lower,upper,crossing):
                    pair = sorted(scores,key=lambda t:(t[0]+t[1]*low1,t[2]))[:2]
                    if last:
                        order = [axes.index(i) for i in range(len(axes))]
                        result = tuple(tuple((*z,end)[j] for j in order) for _,_,_,z,end in pair)
                    else:
                        result = tuple(sorted((key,z) for _,_,key,z,_ in pair))
                    yield low1,high1,result


def layer_sweep(geometry,unit=UNIT):
    spans = [(0,2*unit,(("",()),))]
    for j in range(len(geometry[0])-1):
        new = []
        for lo,hi,state in spans:
            for a,b,label in follow((lo,hi),state,j,geometry):
                check(a==(new[-1][1]+1 if new else 0) and a<=b, "gap in partition")
                if new and new[-1][2]==label:
                    new[-1] = (new[-1][0],b,label)
                else:
                    new.append((a,b,label))
        check(new[-1][1]==2*unit,"abandoned tail")
        spans = new
    return spans


def audit_one(record,doc,system):
    check(record["source"]==token(dict(key=record["key"],spec=doc["spec"],bits=doc["bits"]))
          and record["unit"]==UNIT, "signature")
    g = 1<<doc["bits"]
    world = marg["start"](doc,system)
    check(record["features"]==descriptor(world[5]),"descriptor")
    ceiling = (g*F(doc["real"])*(1+F(doc["spec"]["tolerance"]))).__floor__()
    check(ceiling==record["limit"],"price threshold")
    codes = {}
    count = 0
    for k,name in enumerate(MODES):
        comp = templates(doc,world,name)
        entries = []
        for _,last,pair in layer_sweep(comp):
            count += 1
            entries.append([last,*[codes.setdefault(z,len(codes)) for z in pair]])
        check(entries==record["ranges"][k] and len(entries)<=record["cells"][k]<=2*UNIT+1,
              "different beam on "+record["key"]+"/"+name)
    check([list(k) for k in codes]==record["coords"],"different filters")
    return dict(proposals=len(codes),intervals=count,ticks=2*(2*UNIT+1))


def run(folder,times,receipts):
    names = list(f["keys"](False))+list(s["s"]["keys"](False))
    receipts.mkdir(exist_ok=True,parents=True)
    for i,key in enumerate(names,1):
        name = key+".json"
        file = folder/name
        if not file.exists():
            print("incomplete prefix",i-1,flush=True)
            return
        meta = read(file)
        h = token(meta)
        if times:
            d = read(times/name)
            check(d["receipt"]==h and all(t>=0 for t in d["work"].values()), "changed trace")
        dest = receipts/name
        if dest.exists():
            check(read(dest)["signature"]==h and meta["key"]==key,"old receipt")
        else:
            check(meta["key"]==key,"missing key")
            result = audit_one(meta,*proof(key))
            with dest.open("xb") as data:
                data.write(raw(dict(signature=h,**result)))
        if i%12==0:
            print("audited",i,flush=True)
    check({p.stem for p in folder.glob("*.json")}==set(names),"trace inventory")
    check({p.stem for p in receipts.glob("*.json")}==set(names),"audit inventory")


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--folder",type=Path,required=True)
    p.add_argument("--times",type=Path)
    p.add_argument("--receipts",type=Path,required=True)
    run(**vars(p.parse_args()))
