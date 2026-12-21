"""Standalone exact check of dyadic filters including an interior missing site."""
from fractions import Fraction as F
from math import comb,factorial
from pathlib import Path
import argparse
import json


def check(ok,reason):
    if not ok:
        raise ValueError(reason)


def dot(x,y):
    return sum(a*b for a,b in zip(x,y,strict=True))


def product(x,sign):
    return [u+sign*v for u,v in zip(x+[0],[0]+x)]


def power(j):
    return [comb(j,i) for i in range(j+1)]


def shift(poly,at,size):
    v=[0]*at+poly
    check(len(v)<=size,"oversized chart column")
    return v+[0]*(size-len(v))


def determinant(mat):
    a=[list(map(F,row)) for row in mat]
    d=1
    for j in range(len(a)):
        swap=next((i for i in range(j,len(a)) if a[i][j]),None)
        check(swap is not None,"singular integral coordinates")
        if j!=swap:
            a[j],a[swap]=a[swap],a[j]
            d=-d
        x=a[j][j]
        d*=x
        for i in range(j+1,len(a)):
            if a[i][j]:
                m=a[i][j]/x
                a[i]=[u-v*m for u,v in zip(a[i],a[j])]
    return d


def response(spec):
    k=spec["k"]
    s=spec["size"]
    t=spec["lag"]
    tag=spec["family"]
    check(type(k) is int and type(s) is int and k>=1 and s>=1 and
          type(t) is int and t>=0,"parameters")
    n=k+s
    sites=list(range(n+1))
    if tag=="missing":
        check(1<=t<=s,"missing site")
        sites=list(range(n+2))
        sites.remove(t)
        answer=[t**j for j in range(k+1)]
    elif tag=="change":
        check(t>=1,"time difference")
        answer=[(-t)**j-(1-t)**j for j in range(k+1)]
    else:
        check(t==0,"extra parameter")
        if tag=="derivative":
            answer=[0]*k+[(-1)**k*factorial(k)]
        else:
            check(tag in ("forecast","block"),"unknown measurement")
            offsets=[-1] if tag=="forecast" else [-1,-2,-3]
            answer=[sum(i**j for i in offsets) for j in range(k+1)]
    return sites,answer


def chart(spec):
    k,s=spec["k"],spec["size"]
    p=spec["lag"] if spec["family"]=="missing" else 0
    length=s+int(p>0)
    def difference(v):
        for _ in range(k+1):
            v=product(v,-1)
        return v
    basis=[]
    for i in range(s-p):
        h=(s-p-1-i)//2
        basis.append(shift([(-1)**h*a for a in power(i)],h+p+int(p>0),length))
    for i in range(p):
        # Start at site i, then subtract the unique multiple starting
        # at the missing site that removes its coefficient.
        q=shift(power(s-p),i,length)
        d=difference(q)[p]
        basis.append([a-d*b for a,b in zip(q,shift(power(s-p),p,length))])
    free=[i for i in range(length) if not p or i!=p]
    check(abs(determinant([[col[i] for i in free] for col in basis]))==1,
          "incomplete integer basis")
    result=[]
    for q in basis:
        x=difference(q)
        if p:
            check(x.pop(p)==0,"used the missing reading")
        result.append(x)
    return result


def legal(row,sites,answer,gain):
    check(len(row)==len(sites) and all(sum(x*i**j for x,i in zip(row,sites))==gain*t
            for j,t in enumerate(answer)),"wrong polynomial response")


def origin(sites,goal,gain):
    # Interpolate on the first k+1 consecutive available readings.
    # In the missing case the known integer solution uses the later run.
    count=len(goal)
    start=0 if sites[-1]==len(sites)-1 else next(j for j,x in enumerate(sites) if x!=j)
    nodes=sites[start:start+count]
    check(len(nodes)==count and nodes[-1]-nodes[0]==count-1,"origin nodes")
    row=[0]*len(sites)
    for i,x in enumerate(nodes):
        poly=[1]
        den=1
        for z in nodes:
            if x!=z:
                poly=[a-b*z for a,b in zip([0]+poly,poly+[0])]
                den*=x-z
        q=F(gain*dot(goal,poly),den)
        check(q.denominator==1,"nonintegral origin")
        row[start+i]=int(q)
    legal(row,sites,goal,gain)
    return row


def check_tree(node,base,cols,free,w,upper):
    j,down,up,kids=node
    check(type(j) is int and j in free and isinstance(kids,list),"split")
    rest=free-{j}
    interval=[]
    for item,orientation in ((down,-1),(up,1)):
        den,*linear=item
        check(all(type(a) is int for a in item) and den>0 and len(linear)==len(w)
              and all(abs(a)<=den*b for a,b in zip(linear,w)),"invalid supporting inequality")
        check(not any(dot(linear,cols[i]) for i in rest),"depends on a free entry")
        slope=dot(linear,cols[j])
        check(slope*orientation>0,"slope sign")
        v=(upper*den-dot(linear,base))/slope
        interval.append(v.__ceil__() if orientation<0 else v.__floor__())
    lo,hi=interval
    check(len(kids)==max(0,hi-lo+1) and (rest or not kids),"uncovered value")
    count=1
    for value,child in enumerate(kids,lo):
        updated=[a+b*value for a,b in zip(base,cols[j])]
        count+=check_tree(child,updated,cols,rest,w,upper)
    return count


def verify(data):
    spec=data["spec"]
    sites,goal=response(spec)
    columns=chart(spec)
    w=spec["noise"] or [1]*len(sites)
    check(len(w)==len(sites) and all(type(u) is int and u>0 for u in w),"weight vector")
    u,g=[list(map(F,data[key])) for key in ("row","dual")]
    legal(u,sites,goal,1)
    for col in columns:
        legal(col,sites,[0]*len(goal),1)
        check(dot(g,col)==0,"wrong dual")
    real=F(data["real"])
    check(len(g)==len(u) and all(abs(x)<=a for x,a in zip(g,w))
          and dot(u,g)==dot(map(abs,u),w)==real>0,"real optimum")
    rows=data["x"]
    bits=data["bits"]
    check(type(bits) is int and bits>=0 and all(type(v) is int for v in rows),"witness")
    gain=1<<bits
    legal(rows,sites,goal,gain)
    tolerance=F(spec["tolerance"])
    limit=(1+tolerance)*real*gain
    check(tolerance>0 and dot(map(abs,rows),w)<=limit,"noise")
    if not bits:
        check(data["tree"] is None,"redundant tree")
        return 0
    base=origin(sites,goal,gain//2)
    return check_tree(data["tree"],base,columns,set(range(len(columns))),w,limit/2)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("files",nargs="+",type=Path)
    o=p.parse_args()
    nodes=sum(verify(json.loads(q.read_bytes())) for q in o.files)
    print(len(o.files),"thresholds verified by",nodes,"proof nodes")
