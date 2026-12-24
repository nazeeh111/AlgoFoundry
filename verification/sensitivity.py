"""Prove both continuous phase bounds and two integer depth thresholds."""
from fractions import Fraction as F
from hashlib import sha256
from math import isqrt,isfinite
from pathlib import Path
from time import process_time,perf_counter
import argparse
import json
import runpy

HERE=Path(__file__).parent
compressed=runpy.run_path(str(HERE/"compressed.py"))
normal=runpy.run_path(str(HERE/"wide.py"))
moments=runpy.run_path(str(HERE/"missing_constants.py"))
direct=runpy.run_path(str(HERE/"missing.py"))
check=compressed["check"]
LOCK="3f2545120e326375381d6e292485cca55f44a325"


def read(path):
    return json.loads(path.read_bytes())


def save(path,data):
    content=(json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
    if path.exists():
        check(path.read_bytes()==content,"different existing result")
    else:
        with path.open("xb") as out:
            out.write(content)


def interval(lo,hi):
    check(lo<=hi,"invalid interval")
    return [(lo*10**12).__floor__(),(hi*10**12).__ceil__()]


def radicand(n):
    a=isqrt(n*10**60)
    return F(a,10**30),F(a+1,10**30)


def scale_bound(n,low,high):
    products=[v*s/2 for v in (low,high) for s in radicand(n)]
    return interval(min(products),max(products))


def constant_bounds(proof):
    t0,t1,a0,a1=normal["enclosure"](proof)
    unit=10**(5+proof["digits"])
    r0=F(proof["radii"][1]-1,unit)
    r1=F(proof["radii"][2]+2,unit)
    h=moments["h"]
    M0,M1=moments["mass"]()
    f0,f1=moments["norm"](F(0),"0.6744897501")
    # Two normal densities divided by their common normalizer.
    check(0<r0-t1/2<r1+t1/2<1,"density interval")
    mu0=(h(r1-t0/2)[0]-h(r0+t0/2)[1])/M1
    mu1=(h(r0-t1/2)[1]-h(r1+t1/2)[0])/M0
    nu0=F(101,100)*f0-t1*mu1
    nu1=F(101,100)*f1-t0*mu0
    check(0<mu0<mu1 and 0<nu0<nu1,"derivative")
    k0=2*a0+t0*nu0/mu1
    k1=2*a1+t1*nu1/mu0
    return dict(kappa=interval(k0,k1),limit=interval(mu0*k0/f1,mu1*k1/f0),
                mu=interval(mu0,mu1),nu=interval(nu0,nu1))


def pair(table,doc):
    p=doc["precision"]
    n=doc["width"]
    low,high=compressed["limits"](n,p,doc["terms"]-1,doc["radius"])
    v,w=[compressed["coordinate"](s,n) for s in doc["real"]]
    best=table.optimal(v,w)
    return best,v,w,low*F(100,101),high*F(100,101)


def floor_check(n,proof):
    lo,hi,_,_=normal["enclosure"](proof)
    def shift(t):
        return isqrt(n*t.numerator**2)//t.denominator
    exact=shift(lo)
    check(exact==shift(hi),"insufficient phase bracket")
    return shift(F(200076084670672923,10**18)),exact


def fixed(data):
    check(data["width"]==281474976713251,"test width")
    bounds={}
    for name,cap in (("p16",F(1009996,1000000)),("p32",F(101,100))):
        doc=data[name]["certificate"]
        check(doc["width"]==data["width"] and doc["precision"]==int(name[1:]),"case identity")
        compressed["verify"](doc)
        table=compressed["Table"](doc["width"],doc["radius"],doc["terms"]-1)
        R,origin,_,lo,hi=pair(table,doc)
        C=1<<doc["upper"]
        x,y=doc["integer"]
        raw=table.price(x,C,y)[0]/(C*R)
        check(raw*hi<=cap,"altered allowance failed")
        table.previous(C//2,R*cap*hi,origin,doc["medians"])
        bounds[str(cap-1)]=dict(minimum=doc["upper"],relative_excess=interval(raw*lo-1,raw*hi-1))
    return bounds


def profiles(data):
    n,p,k,d=data["width"],data["precision"],data["radius"],data["phase"]
    check(p==48 and type(d) is int and
          d*d*10**36<=n*200076084670672923**2<(d+1)**2*10**36,"phase")
    table=compressed["Table"](n,k,data["terms"]-1)
    R,v,w,lo,hi=pair(table,data)
    direct_check=n==(1<<12)+17
    if direct_check:
        coeff=list(direct["system"](n))
        full=direct["real_bound"](coeff,v,w)
    prices=[]
    direct_prices=[]
    h=n-4
    for sign,name in ((-1,"negative"),(1,"positive")):
        origin=F(2*sign*d,h*h*n)-F(1,h)
        j=data[name]
        check(type(j) is int and max(2,table.lo)<=j<=table.hi,"invalid pivot")
        y=F(n-j,j-1)+(n-1)*F(n-j,j)*origin
        cost,_,s,zero=table.price(origin,1,y)
        check(abs(s)<=sum(abs(u) for _,_,u in zero),"profile subgradient")
        prices.append(cost/R)
        if direct_check:
            optimum=direct["median"](coeff,origin,1)
            value=direct["actual"](coeff,origin,1,optimum)
            check(direct["actual"](coeff,origin,1,y)==value,"direct profile minimum")
            check(cost*lo/R<=value/full<=cost*hi/R,"outside profile interval")
            direct_prices.append(value/full)
    a,b=prices
    result=dict(negative=interval(a*lo,a*hi),positive=interval(b*lo,b*hi),
                scaled=scale_bound(n,a*lo-b*hi,a*hi-b*lo),direction=bool(a*lo>b*hi))
    if direct_check:
        x,y=direct_prices
        result["direct"]=scale_bound(n,x-y,x-y)
    return result


def audit(root,folder,clocks,out,cost=None):
    src=read(folder/"inputs.json")
    check(src["lock"]==LOCK and src==read(clocks/"inputs.json"),"signed test identity")
    check(all(sha256(Path(f).read_bytes()).hexdigest()==h for f,h in src["files"].items()),"input files")
    exponents=(12,16,20,24,32,40,48,56)
    check(src["widths"]=={str(r):2**r+17 for r in exponents},"wrong signed widths")
    expected={"inputs",*map(str,exponents)}
    check(all({f.stem for f in d.glob("*.json")}==expected for d in (folder,clocks)),"inventory")
    tests={}
    def timed(label,fn,*args):
        t=process_time(),perf_counter()
        z=fn(*args)
        tests[label]=[process_time()-t[0],perf_counter()-t[1]]
        return z
    original=read(root/"compressed"/"critical-48-1.json")
    limits=timed("constants",constant_bounds,original["phase"]["proof"])
    proof=original["phase"]["proof"]
    contrast=floor_check((1<<120)+17,proof)
    check(contrast==(230672020574359138,230672020574359139),"long extension")
    print("selection floors at exponent 120",contrast,flush=True)
    result=dict(constants=limits,fixed=timed("thresholds",fixed,original),profiles={},costs={})
    print(result["constants"],result["fixed"],flush=True)
    for r in exponents:
        path=folder/(str(r)+".json")
        doc=read(path)
        price=read(clocks/path.name)
        check(doc["width"]==src["widths"][str(r)] and
              price["digest"]==sha256(path.read_bytes()).hexdigest(),"signed profile")
        check(set(price["prices"])=={"setup","profiles"} and
              all(isfinite(u) and u>=0 for vals in price["prices"].values() for u in vals),
              "invalid costs")
        check(floor_check(doc["width"],proof)==(doc["phase"],doc["phase"]),"phase floor")
        obj=timed(str(r),profiles,doc)
        result["profiles"][str(r)]=obj
        result["costs"][str(r)]=price["prices"]
        print(r,obj["scaled"],obj["direction"],flush=True)
    save(out,result)
    if cost:
        save(cost,tests)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results"))
    p.add_argument("--folder",type=Path,default=Path("results/sensitivity"))
    p.add_argument("--clocks",type=Path,default=Path("results/sensitivity-cost"))
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cost",type=Path)
    audit(**vars(p.parse_args()))
