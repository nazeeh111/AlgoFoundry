"""Closed-neighborhood sums on the dual tree of an ear triangulation.

The earlier stopping rule sees only the line graph. The matching verifier
is separate. We never give it a geometric predicate or an optimal solution.
"""
from collections import defaultdict
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import argparse
import json

from .boundary import MODEL, schedule
from .cactus_compiler import emit, cycle_blocks
from .matrix import Matrix, validate

SOURCES = {
    "110m":"e59fa515ed84a8c49f1ef97717074c0b368e4ec0c92c6e7a8f4ae3c8ef2918d4",
    "50m":"7b3a1a34e6a515b27042209811a1ead71a89a3406597348d3f3eeb1b8fdc1e89",
}


def area(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def contains(a,b,t):
    return (not area(a,b,t) and
            min(a[0],b[0])<=t[0]<=max(a[0],b[0]) and
            min(a[1],b[1])<=t[1]<=max(a[1],b[1]))


def cross(a,b,c,d):
    if (max(a[0],b[0])<min(c[0],d[0]) or max(c[0],d[0])<min(a[0],b[0]) or
        max(a[1],b[1])<min(c[1],d[1]) or max(c[1],d[1])<min(a[1],b[1])):
        return False
    return area(a,b,c)*area(a,b,d)<=0 and area(c,d,a)*area(c,d,b)<=0


def clean(coords):
    places=max(0,max(-v.as_tuple().exponent for xy in coords for v in xy))
    pts=[]
    for x,y in coords:
        p=(int(x.scaleb(places)),int(y.scaleb(places)))
        if not pts or pts[-1]!=p:
            pts.append(p)
    if pts and pts[-1]==pts[0]:
        pts.pop()
    while len(pts)>=3:
        redundant=next((i for i,p in enumerate(pts) if contains(pts[i-1],pts[(i+1)%len(pts)],p)),None)
        if redundant is None:
            break
        pts.pop(redundant)
    if len(pts)<4:
        return None,"too few vertices"
    if len(set(pts))!=len(pts):
        return None,"repeated vertex"
    for i,a in enumerate(pts):
        if not area(pts[i-2],pts[i-1],a):
            return None,"backtracking side"
        for j in range(i-1):
            if i==len(pts)-1 and j==0:
                continue
            if cross(pts[i-1],a,pts[j-1],pts[j]):
                return None,"self-intersection"
    return pts,places


def source(scale):
    raw=Path(f"data/ne_{scale}_lakes.geojson").read_bytes()
    if sha256(raw).hexdigest()!=SOURCES[scale]:
        raise ValueError("source revision")
    data=json.loads(raw,parse_int=Decimal,parse_float=Decimal)
    cases,excluded=[],[]
    for i,row in enumerate(data["features"]):
        geo=row["geometry"]
        if geo["type"]!="Polygon":
            raise ValueError("new geometry type")
        if len(geo["coordinates"])!=1:
            excluded.append([i,"holes"])
            continue
        pts,places=clean(geo["coordinates"][0])
        if pts is None:
            excluded.append([i,places])
        else:
            cases.append(dict(scale=scale,id=i,name=row["properties"].get("name"),
                              vertices=pts,places=places))
    return cases,excluded


def twice(vertices):
    return sum(vertices[i-1][0]*y-vertices[i-1][1]*x for i,(x,y) in enumerate(vertices))


def triangulate(vertices,mode):
    if mode not in ("short","long"):
        raise ValueError("diagonal selection")
    current=list(range(len(vertices)))
    if twice(vertices)<0:
        current.reverse()
    faces=[]
    while len(current)>3:
        candidates=[]
        for t,v in enumerate(current):
            u,w=current[t-1], current[(t+1)%len(current)]
            a,b,c=vertices[u],vertices[v],vertices[w]
            value=area(a,b,c)
            if value>0:
                weight=(a[0]-c[0])**2+(a[1]-c[1])**2
                candidates.append((weight if mode=="short" else -weight,value,v,t,u,w))
        for _,_,v,t,u,w in sorted(candidates):
            a,b,c=vertices[u],vertices[v],vertices[w]
            if not any(area(a,b,vertices[i])>=0 and area(b,c,vertices[i])>=0
                       and area(c,a,vertices[i])>=0 for i in current if i not in (u,v,w)):
                faces.append((u,v,w))
                current.pop(t)
                break
        else:
            raise ValueError("ear clipping stalled")
    faces.append(tuple(current))
    return faces


def dual(pts,faces):
    def edge(i,j):
        return (i,j) if i<j else (j,i)
    if len(faces)!=len(pts)-2:
        raise ValueError("face count")
    owned=defaultdict(list)
    total=0
    for k,f in enumerate(faces):
        value=area(*(pts[i] for i in f))
        if value<=0:
            raise ValueError("inverted triangle")
        total+=value
        for i,v in enumerate(f):
            owned[edge(f[i-1],v)].append(k)
    if total!=abs(twice(pts)):
        raise ValueError("area mismatch")
    if {e for e,t in owned.items() if len(t)==1}!={edge((i-1)%len(pts),i) for i in range(len(pts))}:
        raise ValueError("boundary mismatch")
    result=[set() for _ in faces]
    for users in owned.values():
        if len(users)==2:
            u,v=users
            result[u].add(v)
            result[v].add(u)
        elif len(users)!=1:
            raise ValueError("nonmanifold mesh")
    validate_tree(result)
    return result


def validate_tree(tree):
    n=len(tree)
    if not n or any(len(ns)>3 or u in ns or any(v<0 or v>=n or u not in tree[v] for v in ns)
                    for u,ns in enumerate(tree)):
        raise ValueError("expected a nonempty simple subcubic tree")
    seen={0}
    todo=[0]
    while todo:
        for v in tree[todo.pop()]-seen:
            todo.append(v)
            seen.add(v)
    if len(seen)!=n or sum(map(len,tree))!=2*(n-1):
        raise ValueError("expected a tree")


def problem(tree,name):
    return Matrix.sets(name,[ns|{i} for i,ns in enumerate(tree)])


def line_graph(tree):
    """The two endpoints, their common sum and the two consuming rows."""
    validate_tree(tree)
    edges=[(i,j) for i,a in enumerate(tree) for j in sorted(a) if i<j]
    incidence=[[] for _ in tree]
    for k,(u,v) in enumerate(edges):
        incidence[u].append(k)
        incidence[v].append(k)
    conflicts=[(set(incidence[u])|set(incidence[v]))-{i} for i,(u,v) in enumerate(edges)]
    cycle_blocks(conflicts)
    return [(u,v,u,v) for u,v in edges],conflicts


def compile_tree(tree,name="mesh",*,audit=False):
    faces,g=line_graph(tree)
    selected,counts=schedule(g,json.loads(MODEL.read_bytes()),audit=audit)
    t=problem(tree,name)
    p=emit(t,faces,selected)
    validate(t,p)
    return p,selected,counts


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scale",choices=SOURCES,default="110m")
    p.add_argument("--index",type=int,default=0)
    p.add_argument("--diagonal",choices=("short","long"),default="short")
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    items,skip=source(args.scale)
    case=next((d for d in items if d["id"]==args.index),None)
    if case is None:
        p.error(dict(skip).get(args.index,"not a source feature"))
    v=case["vertices"]
    triangles=triangulate(v,args.diagonal)
    g=dual(v,triangles)
    program,selected,counts=compile_tree(g,audit=True)
    result=dict(**case,triangles=triangles,adjacency=list(map(sorted,g)),program=program,
                direct=2*(len(g)-1),additions=len(program["ops"]),reuse=selected,counts=counts)
    if args.out:
        args.out.parent.mkdir(parents=True,exist_ok=True)
        with args.out.open("x") as f:
            json.dump(result,f,indent=2)
        print(case["name"],len(g),"cells",result["direct"],"to",result["additions"])
    else:
        print(json.dumps(result))


if __name__=="__main__":
    main()
