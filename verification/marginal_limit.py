"""One of 128 paths works. No nonnegative shared shock law chooses it.

Standard library only. Reconstruct the two decision inputs using exact
conditional moments and integer square roots. The score obstruction
concerns exact arithmetic on seven-place inputs.
"""
from fractions import Fraction as F
from itertools import combinations,product
from math import isqrt
from pathlib import Path
import argparse
import json
import runpy

signals=runpy.run_path(str(Path(__file__).with_name("prediction.py")))
check,dot=signals["check"],signals["dot"]
S=10**7


def solve(matrix,target):
    n=len(matrix)
    M=[[*map(F,row),F(t)] for row,t in zip(matrix,target,strict=True)]
    for i in range(n):
        j=next(j for j in range(i,n) if M[j][i])
        M[i],M[j]=M[j],M[i]
        M[i]=[v/M[i][i] for v in M[i]]
        for j in range(n):
            if i!=j:
                M[j]=[u-a*M[j][i] for u,a in zip(M[j],M[i])]
    return [row[-1] for row in M]


def ray(y,direction,cap):
    """Intersect the piecewise affine norm with the cap, moving forward."""
    k=F(0)
    ends=sorted({-u/d for u,d in zip(y,direction) if d and u*d<0})
    for z in ends+[None]:
        price=sum(abs(a+k*d) for a,d in zip(y,direction))
        slope=sum((abs(d) if a+k*d==0 else d if a+k*d>0 else -d)
                  for a,d in zip(y,direction))
        if slope>0:
            q=k+(cap-price)/slope
            if z is None or q<=z:
                check(q>0 and sum(abs(u+q*v) for u,v in zip(y,direction))==cap,"ray")
                return q
        k=z
    raise ValueError("unbounded ray")


def geometry(doc,b,H):
    C=1<<doc["bits"]
    real=F(doc["real"])
    J=doc["inactive"]
    base=[H[i] for i in J]
    optimum=solve(base,[-b[i] for i in J])
    shift=[F(v) for v in doc["row"]]
    n=len(J)
    axes=[]
    for i,sign in product(range(n),(-1,1)):
        col=solve(base,[sign*int(j==i) for j in range(n)])
        radius=ray(shift,[dot(h,col) for h in H],real*F(101,100))
        axes.append([v*C*radius for v in col])
    mu=[sum(t)/(n+1) for t in zip(*axes)]
    m=[u*C+z for u,z in zip(optimum,mu)]
    V=[[(sum(u[i]*u[j] for u in axes)/(n+1)-mu[i]*mu[j])/(n+2)
          for j in range(n)] for i in range(n)]
    return m,V


def apply(m,V,path):
    """Condition from the original matrix, without incremental updates."""
    ids=list(path)
    if not ids:
        return m[:]
    d=solve([[V[i][j] for j in ids] for i in ids],[path[i]-m[i] for i in ids])
    return [z+sum(row[j]*a for j,a in zip(ids,d)) for row,z in zip(V,m)]


def pivots(m,V):
    n=len(m)
    order=[]
    directions=[]
    while len(order)<n:
        axes={}
        for j in sorted(set(range(n))-set(order)):
            zeroes={i:0 for i in order}
            axes[j]=apply(V[j],V,zeroes)
        j=min(axes,key=lambda k:axes[k][k])
        order.append(j)
        check(axes[j][j]>0,"conditional variance")
        directions.append([v/axes[j][j] for v in axes[j]])
    return order,directions


def radical(x):
    y=x*S*S
    p=isqrt(y.numerator//y.denominator)
    d=4*y-(2*p+1)**2
    return p+int(d>0 or (not d and p%2))


def row_inputs(x,g,B,m,order):
    f=[abs(m[j]-round(m[j])) for j in order]
    rows=[]
    for reading,dual,a in zip(x,g,B,strict=True):
        u=sum(t*t for t in a)/12
        p=sum((z*t)**2 for z,t in zip(a,f,strict=True))
        rows.append((round(S*abs(reading)),round(S*(abs(reading)-dual*reading)),
                     radical(u),radical(p),round(S*f[0]*abs(a[0]))))
    return rows


def upper(near,other):
    # For each region of the second cost, the first cost minus the
    # second is convex. Recession slopes are coordinatewise nonpositive.
    slope=[sum(q[j]-t[j] for q,t in zip(near,other)) for j in (2,3,4)]
    check(max(slope)<=0,"strict growth at infinity")
    axes=[(1,0,0,0),(0,1,0,0),(0,0,1,0)]
    planes=axes+[(u,p,f,x) for x,g,u,p,f in other if u+p+f]
    vertices=set()
    for triple in combinations(planes,3):
        try:
            w=solve([q[:3] for q in triple],[q[-1] for q in triple])
        except StopIteration:
            continue
        if min(w)>=0:
            vertices.add(tuple(w))
    def cost(A,w):
        return sum(g+max(0,dot(q,w)-x) for x,g,*q in A)
    maximum=max(cost(near,w)-cost(other,w) for w in vertices)
    return len(vertices),slope,maximum/S


def run(src):
    d=json.loads(src.read_bytes())
    doc=d["reference"]["proof"]
    spec=doc["spec"]
    check(spec==dict(degree=4,drift=1,extras=[],family="cycle",lag=1,noise=[],
                     period=2,size=8,tolerance="1/100"),"cycle case")
    nodes=signals["verify"](doc)
    check(doc["bits"]==6 and F(doc["real"])==F(2519,435),"certified threshold")
    M,target,b,cols=signals["system"](spec)
    H=list(zip(*cols))
    m,V=geometry(doc,b,H)
    order,L=pivots(m,V)
    check(order==d["order"]==[7,5,3,1,6,4,2,0],"pivot schedule")
    C=64
    budget=F(C,100)*F(doc["real"])
    dual=list(map(F,doc["dual"]))
    def readings(y):
        return [C*a+dot(h,y) for a,h in zip(b,H)]
    signals_at_pivot={}
    leaves={}
    def visit(path,fixed):
        i=len(path)
        j=order[i]
        means=apply(m,V,fixed)
        t=round(means[j])
        if i==7:
            z=[fixed[k] if k!=j else t for k in range(8)]
            x=readings(z)
            check([dot(a,x) for a in M]==[C*v for v in target],"moment")
            leaves[path]=sum(map(abs,x))
            return
        for c,value in enumerate((t,t+1 if means[j]>=t else t-1)):
            f={**fixed,j:value}
            if path=="0000":
                u=apply(m,V,f)
                B=[[dot(h,axis)/budget for axis in L[i+1:]] for h in H]
                signals_at_pivot[c]=row_inputs([v/budget for v in readings(u)],dual,B,u,order[i+1:])
            visit(path+str(c),f)
    visit("",{})
    valid={p:n for p,n in leaves.items() if n<=101*budget}
    check(len(leaves)==128 and valid=={"0000100":374},"unique working path")
    count,slopes,maximum=upper(signals_at_pivot[0],signals_at_pivot[1])
    check(maximum<F(-1,100),"gap too small")
    return dict(nodes=nodes,paths=len(leaves),valid=valid,inputs=signals_at_pivot,
                vertices=count,slopes=slopes,upper=str(maximum))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--src",type=Path,default=Path("results/marginal-panel/cycle-04-08-standard.json"))
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    obj=run(args.src)
    if args.out:
        text=json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n"
        if args.out.exists():
            check(args.out.read_text()==text,"different proof")
        else:
            args.out.write_text(text)
    print({k:v for k,v in obj.items() if k!="inputs"})
