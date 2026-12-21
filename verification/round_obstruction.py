"""Standalone proof of an order obstruction invisible in every pair test."""
from fractions import Fraction as F
from itertools import permutations,product
from math import comb,prod
from pathlib import Path
import argparse
import json


def check(ok,msg):
    if not ok:
        raise ValueError(msg)


def dot(u,v):
    return sum(x*y for x,y in zip(u,v,strict=True))


def linear(matrix,rhs):
    a=[list(map(F,row))+[F(y)] for row,y in zip(matrix,rhs,strict=True)]
    for k in range(len(a)):
        i=next(i for i in range(k,len(a)) if a[i][k])
        a[i],a[k]=a[k],a[i]
        a[k]=[x/a[k][k] for x in a[k]]
        for i in range(len(a)):
            if i!=k:
                a[i]=[x-a[i][k]*v for x,v in zip(a[i],a[k])]
    return [row[-1] for row in a]


def conditional(mean,cov,assigned,i):
    if not assigned:
        return mean[i]
    matrix=[[cov[j][k] for k in assigned] for j in assigned]
    dev=[assigned[k]-mean[k] for k in assigned]
    return mean[i]+dot([cov[i][k] for k in assigned],linear(matrix,dev))


def example():
    C=512
    w=[3,2,3,2,5,4,3,4,3]
    x=[F(a*C,14) for a in (2,-5,0,7,0,-7,0,5,-2)]
    g=[F(a,70) for a in (210,-140,115,140,-104,-280,-95,280,-210)]
    check(all(sum(i**k*z for i,z in enumerate(x))==(0 if k<5 else -120*C)
              for k in range(6)),"real formula")
    check(all(abs(y)<=v for y,v in zip(g,w)),"dual feasibility")
    for_difference=g
    for _ in range(6):
        for_difference=[b-a for a,b in zip(for_difference,for_difference[1:])]
    check(not any(for_difference),"dual degree")
    norm=lambda a:dot(w,map(abs,a))
    check(norm(x)==dot(g,x)==6*C,"optimality")
    cap=F(126,125)*norm(x)
    b=[C*(-1)**j*comb(5,j) for j in range(9)]
    a=[(-1)**i*comb(6,i) if 0<=i<=6 else 0 for i in range(9)]
    def power(i):
        return a[i] if 0<=i<len(a) else 0
    H=[[-power(i-1),power(i)+power(i-1),power(i)+2*power(i-1)+power(i-2)]
       for i in range(9)]
    J=(2,4,6)
    T=[H[i] for i in J]
    origin=linear(T,[-b[i] for i in J])
    def row(z):
        return [p+dot(v,z) for p,v in zip(b,H)]
    check(row(origin)==x,"coordinate origin")

    # Obtain the endpoints using all 512 signed sums, independently
    # of the line solver and the supplied dual certificate.
    rays=[]
    for j in range(3):
        col=linear(T,[int(j==k) for k in range(3)])
        delta=[dot(z,col) for z in H]
        choices=[]
        for side in (-1,1):
            bounds=[]
            for signs in product((-1,1),repeat=9):
                q=[v*y for v,y in zip(w,signs)]
                slope=side*dot(q,delta)
                if slope>0:
                    bounds.append((cap-dot(q,x))/slope)
            radius=min(bounds)
            end=[radius*side*t for t in col]
            check(norm(row([u+v for u,v in zip(origin,end)]))==cap,"radial endpoint")
            choices.append((radius,end))
        rays.append(choices)

    # Integrate the eight tetrahedra separately. The determinant common
    # to all volumes cancels. Conditional second moments have numerators
    # one off the diagonal and two on it, over 4*5.
    mass=0
    first=[F(0)]*3
    second=[[F(0)]*3 for _ in range(3)]
    for tetra in product(*rays):
        weight=prod(t[0] for t in tetra)
        mass+=weight
        vertices=[origin]+[[p+q for p,q in zip(origin,t[1])] for t in tetra]
        for i in range(3):
            first[i]+=weight*sum(v[i] for v in vertices)/4
            for j in range(3):
                second[i][j]+=weight*sum((1+(r==s))*u[i]*v[j]
                    for r,u in enumerate(vertices) for s,v in enumerate(vertices))/20
    m=[z/mass for z in first]
    V=[[second[i][j]/mass-m[i]*m[j] for j in range(3)] for i in range(3)]
    nearest=list(map(round,m))
    check(nearest==[-256,-365,-73],"initial coordinate")
    records=[]
    for order in permutations(range(3)):
        fixed={}
        path=[]
        for j in order:
            value=conditional(m,V,fixed,j)
            path.append(str(value))
            fixed[j]=round(value)
            if len(fixed)<=2:
                check(nearest[j]==fixed[j],"visible in a proper prefix")
        coords=[fixed[i] for i in range(3)]
        y=row(coords)
        cost=norm(y)
        valid=cost<=cap
        check(valid==(order[-1]==1) and cost==(3090 if valid else 3104),"disagreement")
        records.append(dict(order=order,means=path,coords=coords,row=y,norm=cost,valid=valid))
    return dict(gain=C,weights=w,limit=str(cap),origin=list(map(str,origin)),mean=list(map(str,m)),
                covariance=[list(map(str,v)) for v in V],orders=records)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path)
    o=p.parse_args()
    data=example()
    for item in data["orders"]:
        print(item["order"],item["coords"],item["norm"],item["valid"])
    if o.out:
        payload=(json.dumps(data,sort_keys=True,separators=(",",":"))+"\n").encode()
        if o.out.exists():
            check(o.out.read_bytes()==payload,"unexpected proof bytes")
        else:
            with o.out.open("xb") as dest:
                dest.write(payload)
