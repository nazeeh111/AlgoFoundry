"""Independent rational primal/dual check and noise experiments on fixed grids."""
from fractions import Fraction as F
from math import comb,factorial,prod,lcm
from pathlib import Path
from statistics import median
import argparse
import json


def check(ok,message):
    if not ok:
        raise ValueError(message)


def extremum(k,r):
    """Exchange one alternating reference point at a time on the finite grid."""
    nodes=[i*r//k for i in range(k+1)]
    path=[]
    while True:
        denominator=[prod(i-j for j in nodes if j!=i) for i in nodes]
        weights=[F(0)]*(r+1)
        for i,d in zip(nodes,denominator):
            weights[i]=F((-1)**k*factorial(k),d)
        value=sum(map(abs,weights))
        check(not path or value<F(path[-1]["norm"]),"exchange must make progress")
        path.append(dict(nodes=nodes.copy(),norm=str(value)))
        y=[sum(F((-1)**j*prod(t-a for a in nodes if a!=i),d)
               for j,(i,d) in enumerate(zip(nodes,denominator))) for t in range(r+1)]
        i=max(range(r+1),key=lambda j:abs(y[j]))
        if abs(y[i])<=1:
            break
        a=max(j for j in range(k) if nodes[j]<i)
        check(nodes[a]<i<nodes[a+1],"reference outside grid")
        slot=a if y[i]*y[nodes[a]]>0 else a+1
        nodes[slot]=i
    return dict(path=path,primal=list(map(str,weights)),dual=list(map(str,y)),
                required_gain=lcm(*(v.denominator for v in weights)))


def verify_real(cert,k,r):
    w=list(map(F,cert["primal"]))
    y=list(map(F,cert["dual"]))
    check(len(w)==len(y)==r+1 and max(map(abs,y))<=1,"dual infeasible")
    for j in range(k+1):
        check(sum(x*comb(i,j) for i,x in enumerate(w))==(0 if j<k else (-1)**k),
              "wrong real-valued response")
    # Vanishing (k+1)-st differences certify the dual is a polynomial of degree <= k.
    higher=y[:]
    for _ in range(k+1):
        higher=[b-a for a,b in zip(higher,higher[1:])]
    check(not any(higher),"dual degree")
    cost=sum(map(abs,w))
    check(sum(a*b for a,b in zip(w,y))==cost,"duality gap")
    check(cert["required_gain"]==lcm(*(a.denominator for a in w)),"clearing denominators")
    return cost


def signed_noise(x,k,gain):
    # A degree-k polynomial, including lower-order nuisance terms, in integer arithmetic.
    signal=[sum((j+3)*(-1)**(j//2)*i**j for j in range(k+1)) for i in range(len(x))]
    exact=(k+3)*(-1)**(k//2)*factorial(k)
    errors=[(-1)**k*((a>0)-(a<0)) for a in x]
    target=F(sum(map(abs,x)),gain)
    for direction in (-1,0,1):
        samples=[s+direction*e for s,e in zip(signal,errors)]
        measured=F((-1)**k*sum(a*y for a,y in zip(x,samples)),gain)
        check(measured-exact==direction*target,"adversarial noise mismatch")
    moment=sum(a*i**(k+1) for i,a in enumerate(x))
    return dict(infinity=str(target),squared_rms=str(F(sum(t*t for t in x),gain**2)),
                first_bias=str(F((-1)**k*moment,gain*factorial(k+1))),
                support=sum(a!=0 for a in x))


def baseline(k,gain,r):
    a=gain.bit_length()-1
    check(gain==2**a,"power of two gain")
    return [sum((-1)**j*comb(k,j)*comb(a,i-j) for j in range(i+1)) for i in range(r+1)]


def study(folder,out):
    cases={}
    dual={}
    manifest=json.loads((folder/"inputs.json").read_bytes())
    for name in manifest["cases"]:
        if not name.startswith("stencil"):
            continue
        row=json.loads((folder/(name+".json")).read_bytes())
        k,r,c=map(int,name.split("-")[1:])
        id_=f"{k}-{r}"
        if id_ not in dual:
            dual[id_]=extremum(k,r)
        lower=verify_real(dual[id_],k,r)
        standard=baseline(k,c,r)
        base=signed_noise(standard,k,c)
        best,x=row["best"]
        actual=signed_noise(x,k,c)
        check(all(len(item)==r+1 and sum(map(abs,item))>=best for item in row["accepted"]),
              "incorrect accepted list")
        for item in row["accepted"]:
            signed_noise(item,k,c)
        check(F(actual["infinity"])==F(best,c)>=lower and
              F(base["infinity"])==F(row["task"]["mass"],c),"bound")
        cases[name]=dict(standard=base,integer=actual,real=str(lower),
                         ratio_to_real=str(F(best,c)/lower),count=len(row["accepted"]))
    check(len(cases)==57,"panel size")
    obj=dict(real_certificates=dual,cases=cases)
    raw=(json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n").encode()
    if out.exists():
        check(out.read_bytes()==raw,"different audit result")
    else:
        out.write_bytes(raw)
    ratios=[F(b["ratio_to_real"]) for b in cases.values()]
    print("checked",len(dual),"rational optima and",sum(b["count"] for b in cases.values()),
          "adversarial tests at both signs and zero")
    print("ratio to the real-valued minimum",*map(float,(min(ratios),median(ratios),max(ratios))))
    for key in ("stencil-08-15-2","stencil-17-22-4"):
        print(key,cases[key])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder",type=Path,default=Path("results/guard-panel"))
    p.add_argument("--out",type=Path,default=Path("results/real-stencils.json"))
    study(**vars(p.parse_args()))
