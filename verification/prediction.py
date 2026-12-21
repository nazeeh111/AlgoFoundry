"""Independent exact checks for bivariate and modulated signal predictors."""
from fractions import Fraction as F
from math import comb
from pathlib import Path
import argparse
import json
import runpy

lib=runpy.run_path(str(Path(__file__).with_name("round_proof.py")))
check,dot=lib["check"],lib["dot"]


def square(A,b):
    """Fraction-free solve on the first rank readings. Also proves full rank."""
    n=len(b)
    v=[list(row)+[z] for row,z in zip(A,b,strict=True)]
    prev=1
    for j in range(n):
        p=next((i for i in range(j,n) if v[i][j]),None)
        check(p is not None,"rank deficiency")
        v[j],v[p]=v[p],v[j]
        pivot=v[j][j]
        for i in range(j+1,n):
            u=v[i][j]
            for k in range(j+1,n+1):
                v[i][k],r=divmod(pivot*v[i][k]-u*v[j][k],prev)
                check(not r,"failed elimination")
        prev=pivot
    x=[0]*n
    for i in reversed(range(n)):
        x[i],r=divmod(v[i][-1]-dot(v[i][i+1:n],x[i+1:]),v[i][i])
        check(not r,"noninteger origin")
    return x


def system(spec):
    k,s=spec["degree"],spec["size"]
    d,p,h=spec["lag"],spec["period"],spec["drift"]
    check(all(type(i) is int and i>0 for i in (k,s,d)),"invalid dimensions")
    if spec["family"]=="surface":
        basis=[(j,n-j) for n in range(k+1) for j in range(n+1)]
        extra=[tuple(x) for x in spec["extras"]]
        check(not p and not h and len(extra)==s,"extra sites")
        points=basis+extra
        for i,(x,y) in enumerate(points):
            check(type(x) is int and type(y) is int and x>=0 and y>=0 and
                  (x,y) not in points[:i] and (not x or (x-1,y) in points[:i]) and
                  (not y or (x,y-1) in points[:i]),"surface grid")
        M=[[x**i*y**j for x,y in points] for i,j in basis]
        target=[(-d)**i*(-1)**j for i,j in basis]
        cols=[]
        for a,b in extra:
            col=[0]*len(points)
            for i in range(a+1):
                for j in range(b+1):
                    col[points.index((a-i,b-j))]=(-1)**(i+j)*comb(a,i)*comb(b,j)
            cols.append(col)
    else:
        check(spec["family"]=="cycle" and p in (2,3) and 0<=h<=k and not spec["extras"],
              "cycle parameters")
        rank=k+1+(p-1)*(h+1)
        points=list(range(rank+s))
        def measure(x):
            # Change the generating basis. Use all low-degree channel
            # moments and only the higher common moments.
            return [x**i*int(x%p==r) for r in range(p) for i in range(h+1)]+[
                    x**i for i in range(h+1,k+1)]
        M=list(zip(*(measure(i) for i in points)))
        target=measure(-d)
        cols=[]
        for j in range(s):
            offset=(s-j-1)//2
            row=[0]*offset+[(-1)**offset]
            for gap,sign,repeats in ((1,1,j),(1,-1,k-h),(p,-1,h+1)):
                for _ in range(repeats):
                    row=[a+sign*b for a,b in zip(row+[0]*gap,[0]*gap+row)]
            cols.append(row+[0]*(len(points)-len(row)))
    m=len(M)
    check(m==len(points)-s,"constraint count")
    b=square([list(r[:m]) for r in M],target)+[0]*s
    check([dot(x,b) for x in M]==target and all(dot(r,col)==0 for r in M for col in cols),
          "wrong moments")
    check(abs(lib["determinant"]([v[m:] for v in cols]))==1,"not all integral solutions covered")
    return M,target,b,cols


def verify(doc):
    spec=doc["spec"]
    M,target,b,cols=system(spec)
    weights=spec["noise"] or [1]*len(b)
    check(len(weights)==len(b) and all(type(v) is int and v>0 for v in weights),"error bounds")
    row=list(map(F,doc["row"]))
    dual=list(map(F,doc["dual"]))
    R=F(doc["real"])
    check([dot(v,row) for v in M]==target and all(abs(u)<=v for u,v in zip(dual,weights,strict=True))
        and all(dot(col,dual)==0 for col in cols) and
        0<R==dot(dual,row)==dot(map(abs,row),weights),"real certificate")
    inactive=doc["inactive"]
    check(inactive==sorted(set(inactive)) and len(inactive)==len(cols) and
          all(type(i) is int and 0<=i<len(b) and not row[i] for i in inactive),"inactive samples")
    lib["determinant"]([[v[i] for v in cols] for i in inactive])
    a,x=doc["bits"],doc["x"]
    check(type(a) is int and a>=0 and all(type(z) is int for z in x),"integer formula")
    C=1<<a
    tolerance=F(spec["tolerance"])
    cap=C*(1+tolerance)*R
    check([dot(v,x) for v in M]==[C*t for t in target] and tolerance>0 and
          dot(map(abs,x),weights)<=cap,"incorrect response or noise")
    if a:
        return lib["check_tree"](doc["tree"],[z*(C//2) for z in b],cols,set(range(len(cols))),weights,cap/2)
    check(doc["tree"] is None,"unexpected tree")
    return 0


if __name__=="__main__":
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument("certificates",nargs="+",type=Path)
    for path in arg.parse_args().certificates:
        print(path.name,verify(json.loads(path.read_bytes())),"lower proof nodes")
