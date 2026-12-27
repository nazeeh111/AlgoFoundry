"""Verify the two new test operators without any generation code.

The ray reader evaluates triangular hat functions on the grid.
The moment reader expands cos(k arccos(x)) by the binomial theorem.
Every price is evaluated in integer physical units.
"""
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256,shake_256
from math import comb
from pathlib import Path
import runpy

basic = runpy.run_path(str(Path(__file__).with_name("round_proof.py")))
check,dot = basic["check"],basic["dot"]


def keys(tiny):
    for label in ("ray","moment"):
        for i in range(4):
            for k in (([4,6,8,9][i],) if tiny else (5,6,7,8,9)):
                for j in range(1 if tiny else 8):
                    for profile in ("uniform","unequal","shift"):
                        yield f"{label}-{i}-{k}-{j}-{profile}"


@lru_cache(maxsize=512)
def layout(seed,label,scale,n,k,rep):
    topic = "-".join(map(str,(label,scale,k,rep)))
    used = [layout(seed,label,scale,n,k,r) for r in range(rep)]
    if seed!="geometry-fixture" and [4,6,8,9][scale]==k:
        used.append(layout("geometry-fixture",label,scale,n,k,0))
    def identifier(*parts):
        word = "/".join(map(str,(seed,"line",topic,*parts)))
        return sha256(word.encode()).hexdigest(),list(parts)
    if label=="ray":
        pool = [identifier(a,j,i) for i in range(n) for j in range(n) for a in (0,1)
                if (a,i,j) not in ((1,0,n-1),(1,n-1,0))]
        start = []
    else:
        pool = [identifier(i) for i in range(15,0,-1)]
        start = [[0]]
    pool.sort()
    for i in range(len(pool)):
        take = start+[pool[(j+i)%len(pool)][1] for j in range(k-len(start))]
        if all(sorted(take)!=sorted(x) for x in used):
            return take
    raise ValueError("inconsistent draw")


def regenerate(seed,key):
    label,level,order,rep,tag = key.split("-")
    k = int(order)
    base = key.rpartition("-")[0]
    n = ((5,6,7,8) if label=="ray" else (17,21,26,32))[int(level)]
    raw = shake_256((seed+"/instrument/"+base).encode()).digest(118)
    channels = layout(seed,label,int(level),n,k,int(rep))
    scalar = 1-2*(raw[0]&1)
    fixed = tag=="uniform"
    shift = tag=="shift"
    if label=="ray":
        h = n
        dy,dx = 1+raw[1]%4,(1+raw[2]%4)*(1-2*(raw[3]&1))
        rhs = (n-1)*(dy+dx)
        selected = [2*(r*dy+c*dx)>=rhs for r in range(n) for c in range(n)]
        gain = n-1
    else:
        check(label=="moment","test family")
        h = 1
        left = raw[1]%(n//2)
        count = n//3+raw[2]%(n//6)
        selected = [t in range(left,left+count) for t in range(n)]
        gain = 5
    t = [scalar if yes else -scalar*int(shift) for yes in selected]
    noise = [20 if fixed else raw[8+j]%21+11 for j in range(n*h)]
    noise.extend(gain*(12 if fixed else raw[96+i]%13+6) for i in range(k))
    return dict(family=label,height=h,width=n,target=t,noise=noise,channels=channels,
                tolerance="1/500" if shift else "1/100")


def moment(n,k,j):
    a = 2*j+1-n
    # Re (a + i sqrt(n^2 - a^2))^k / n^k.
    t = sum(comb(k,2*h)*(a*a-n*n)**h*a**(k-2*h) for h in range(1+k//2))
    return round(F(5*t,n**k))


def probe(spec,channel):
    n = spec["width"]
    if spec["family"]=="moment":
        return [moment(n,channel[0],i) for i in range(n)]
    axis,start,end = channel
    def pixel(i,j):
        if axis:
            i,j = j,i
        cross = start*(n-1)+(end-start)*j
        return max(0,n-1-abs(i*(n-1)-cross))
    return [pixel(i,j) for i in range(n) for j in range(n)]


def system(spec):
    t = spec["target"]
    obs = [probe(spec,c) for c in spec["channels"]]
    check(all(len(t)==len(x) for x in obs),"response size")
    h,s = len(t),len(obs)
    B = [[int(i==j) for i in range(h)]+[r[j] for r in obs] for j in range(h)]
    basis = [[-z for z in r]+[int(j==i) for j in range(s)] for i,r in enumerate(obs)]
    return B,t,t+[0]*s,basis


def physical(spec,system,bits,z):
    B,t,offset,columns = system
    g = 1<<bits
    w = spec["noise"]
    check(len(z)==len(w) and all(type(a) is int for a in z)
          and all(dot(r,z)==g*v for r,v in zip(B,t,strict=True)),"non-exact filter")
    cost = sum(v*abs(a) for v,a in zip(w,z,strict=True))
    # One field and both extrema of the rectangular error set.
    x = [((i*11+7)**2)%101-50 for i in range(len(t))]
    y = x+[-dot(column[:len(x)],x) for column in columns]
    for sign in (1,-1):
        noisy = [v+(e if a>=0 else -e)*sign for v,e,a in zip(y,w,z,strict=True)]
        check(dot(z,noisy)-g*dot(t,x)==sign*cost,"adversarial test")
    return cost


def verify(doc):
    spec = doc["spec"]
    equations = system(spec)
    B,t,base,columns = equations
    price = F(doc["real"])
    y,x = (list(map(F,doc[k])) for k in ("dual","row"))
    w = spec["noise"]
    check(all(dot(r,x)==a for r,a in zip(B,t,strict=True)),"primal")
    check(all(abs(v)<=a for v,a in zip(y,w,strict=True))
          and all(dot(r,y)==0 for r in columns),"dual infeasible")
    check(0<price==dot(y,base)==dot(map(abs,x),w),"real optimality")
    inactive = doc["inactive"]
    check(len(columns)==len(set(inactive))==len(inactive)
          and all(type(i) is int and 0<=i<len(x) and not x[i] for i in inactive),"active face")
    basic["determinant"]([[r[i] for r in columns] for i in inactive])
    b = doc["bits"]
    check(type(b) is int and 0<=b<=80,"bit depth")
    g = 1<<b
    cap = g*price*(1+F(spec["tolerance"]))
    check(physical(spec,equations,b,doc["x"])<=cap,"bad calibration")
    if b==0:
        check(doc["tree"] is None,"unexpected exclusion")
        return 0
    return basic["check_tree"](doc["tree"],[v*(g//2) for v in base],columns,
                               set(range(len(columns))),w,cap/2)
