"""Verify dyadic recovery on a ring or coded image using the physical instrument.

The heat columns are obtained by evolving individual impulses, including
wraparound. No synthesis code, trained weights or matrix library is used.
"""
from fractions import Fraction as F
from hashlib import shake_256
from pathlib import Path
import argparse
import json
import runpy

basic=runpy.run_path(str(Path(__file__).with_name("round_proof.py")))
check,dot=basic["check"],basic["dot"]


def regenerate(seed,key,fixture=False):
    """Independent decoder of a public instrument identifier."""
    what,level,free,rep,profile=key.split("-")
    l,s,r=map(int,(level,free,rep))
    check(what in ("heat","aperture") and profile in ("uniform","unequal","shift"),"key")
    if fixture:
        check(seed=="fixtures" and l in (0,1) and s in (2,3) and not r,"fixture")
        h,w=((1,l+5) if what=="heat" else (2,l+3))
    else:
        check(0<=l<6 and 4<=s<=9 and r in (0,1),"index")
        if what=="heat":
            h,w=1,12+3*l
        else:
            h,w=(3,4,4,5,5,6)[l],(4,4,5,5,6,6)[l]
    n=h*w
    data=iter(shake_256(("%s/field/%s/%d/%d/%d"%(seed,what,l,s,r)).encode()).digest(2+n*(s+1)+s))
    length=w if what=="heat" else h
    offset=next(data)%length
    side=next(data)%2
    target=[]
    for i in range(n):
        pos=i if what=="heat" else i//w
        included=int((pos-offset)%length<(length+1)//2)
        target.append(1 if included!=side else (-1 if profile=="shift" else 0))
    channels=[]
    for j in range(s):
        v=[next(data) for _ in range(n)]
        if what=="heat":
            begin,stop=j*n//s,(j+1)*n//s
            channels.append([(begin+v[0]%(stop-begin)+offset)%n,v[1]%4+1])
        else:
            channels.append([3 if i==j%n else 0 if i==(j+1)%n else x&3 for i,x in enumerate(v)])
    noise=[11+next(data)%19 for _ in range(n)]
    if profile=="uniform":
        noise=[18]*n
    for c in channels:
        v=next(data)
        if what=="heat":
            noise.append((3 if profile=="uniform" else 2+v%4)<<(2*c[1]))
        else:
            noise.append(18 if profile=="uniform" else 9+v%22)
    return dict(family=what,height=h,width=w,target=target,noise=noise,channels=channels,
                tolerance="1/500" if profile=="shift" else "1/100")


def measure(spec,signal):
    channels=spec["channels"]
    if spec["family"]=="heat":
        states=[list(signal)]
        n=len(signal)
        for _ in range(max(c[1] for c in channels)):
            v=states[-1]
            states.append([v[i-1]+2*v[i]+v[(i+1)%n] for i in range(n)])
        values=[states[t][x] for x,t in channels]
    else:
        values=[dot(row,signal) for row in channels]
    return list(signal)+values


def system(spec):
    check(set(spec)=={"family","height","width","target","noise","channels","tolerance"},"spec fields")
    h,w=spec["height"],spec["width"]
    check(type(h) is int and type(w) is int and min(h,w)>0,"dimensions")
    n=h*w
    s=len(spec["channels"])
    check(s>=2 and spec["family"] in ("heat","aperture"),"input family")
    heat=spec["family"]=="heat"
    check(heat==(h==1),"shape")
    for row in spec["channels"]:
        check(all(type(v) is int for v in row),"instrument data")
        if heat:
            check(len(row)==2 and 0<=row[0]<w and 1<=row[1]<=16,"instrument")
        else:
            check(len(row)==n and any(row) and all(0<=v<=3 for v in row),"exposure")
    check(len(spec["noise"])==n+s and all(type(a) is int and a>0 for a in spec["noise"]),"noise")
    y=list(spec["target"])
    check(len(y)==n and any(y) and all(type(v) is int for v in y),"target")
    M=[measure(spec,[int(i==j) for i in range(n)]) for j in range(n)]
    # Extra coefficients are the free coordinates. The identity readings
    # uniquely determine every other coefficient for any integer gain.
    columns=[[-test[n+j] for test in M]+[int(j==u) for u in range(s)] for j in range(s)]
    return M,y,y+[0]*s,columns


def verify(doc):
    spec=doc["spec"]
    M,y,b,cols=system(spec)
    w=spec["noise"]
    row=list(map(F,doc["row"]))
    dual=list(map(F,doc["dual"]))
    real=F(doc["real"])
    check(len(row)==len(dual)==len(w) and [dot(v,row) for v in M]==y,"real response")
    check(all(abs(x)<=u for x,u in zip(dual,w)) and all(dot(dual,col)==0 for col in cols)
          and dot(b,dual)==dot(map(abs,row),w)==real>0,"wrong optimality certificate")
    inactive=doc["inactive"]
    check(inactive==sorted(set(inactive)) and len(inactive)==len(cols) and
          all(type(i) is int and 0<=i<len(w) and not row[i] for i in inactive),"inactive entries")
    basic["determinant"]([[col[i] for col in cols] for i in inactive])
    depth=doc["bits"]
    check(type(depth) is int and depth>=0,"depth")
    C=1<<depth
    x=doc["x"]
    check(len(x)==len(w) and all(type(t) is int for t in x)
          and [dot(t,x) for t in M]==[u*C for u in y],"invalid integer measurement")
    eps=F(spec["tolerance"])
    high=real*(1+eps)*C
    price=dot(w,map(abs,x))
    check(eps>0 and price<=high,"outside tolerance")
    # Excite a nontrivial signed field. Align all permissible sensor errors
    # against each sign of the formula to attain both worst cases exactly.
    field=[((i+7)*(i+11))%37-18 for i in range(len(y))]
    z=measure(spec,field)
    truth=dot(field,y)
    for sign in (-1,1):
        measured=[u+sign*v*(1 if f>=0 else -1) for u,v,f in zip(z,w,x)]
        check(dot(measured,x)==truth*C+sign*price,"adversarial input")
    if depth:
        return basic["check_tree"](doc["tree"],[t*(C//2) for t in b],cols,set(range(len(cols))),w,high/2)
    check(doc["tree"] is None,"unexpected certificate at zero")
    return 0


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file",type=Path)
    doc=json.loads(parser.parse_args().file.read_bytes())
    print(verify(doc),"lower proof nodes")
