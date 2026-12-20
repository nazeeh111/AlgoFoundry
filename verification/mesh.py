"""Independent geometry, output and matching audit of the real-outline panels."""
from collections import Counter,defaultdict
from decimal import Decimal
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import argparse
import gzip
import json


def check(ok,why):
    if not ok:
        raise ValueError(why)


def det(a,b,c):
    return a[0]*(b[1]-c[1])+b[0]*(c[1]-a[1])+c[0]*(a[1]-b[1])


def edge(a,b):
    return (a,b) if a<b else (b,a)


def planar(pts,edges):
    bounds = []
    for a,b in edges:
        x,y=pts[a],pts[b]
        bounds.append((min(x[0],y[0]),max(x[0],y[0]),min(x[1],y[1]),max(x[1],y[1]),a,b))
    # A sweep over horizontal projections. No pair of disjoint sides may touch.
    live=[]
    for l,r,b,t,u,v in sorted(bounds):
        live=[z for z in live if z[0]>=l]
        for _,bottom,top,i,j in live:
            if b>top or bottom>t:
                continue
            a,c,d,f=pts[u],pts[v],pts[i],pts[j]
            if u==i or u==j or v==i or v==j:
                common,=set((u,v))&set((i,j))
                pivot=pts[common]
                p,q=[pts[z] for z in (u,v,i,j) if z!=common]
                check(det(p,pivot,q)!=0 or sum((x-y)*(z-y) for x,y,z in zip(p,pivot,q))<0,
                      "overlapping rays")
            else:
                check(det(a,c,d)*det(a,c,f)>0 or det(d,f,a)*det(d,f,c)>0,"crossing sides")
        live.append((r,b,t,u,v))


def ears(pts,triangles,mode):
    """Independently check the order, including each shorter or longer possible ear."""
    ids=list(range(len(pts)))
    if sum(det((0,0),a,b) for a,b in zip(pts,pts[1:]+pts[:1]))<0:
        ids.reverse()
    def rank(a,b,c):
        return ((1 if mode=="short" else -1)*sum((x-y)**2 for x,y in zip(pts[a],pts[c])),
                det(pts[a],pts[b],pts[c]),b)
    for f in triangles[:-1]:
        i=ids.index(f[1])
        check(f==[ids[i-1],ids[i],ids[(i+1)%len(ids)]],"nonconsecutive ear")
        priority=rank(*f)
        for a,b,c in zip(ids[-1:]+ids[:-1],ids,ids[1:]+ids[:1]):
            score=rank(a,b,c)
            if score[1]<=0 or score>priority:
                continue
            # A point is inside the closed triangle iff the absolute areas add up.
            blocker=any(abs(det(pts[a],pts[b],pts[j]))+abs(det(pts[b],pts[c],pts[j]))+
                        abs(det(pts[c],pts[a],pts[j]))==score[1] for j in ids if j not in (a,b,c))
            check(blocker==(score<priority),"wrong diagonal priority")
        del ids[i]
    check(ids==triangles[-1],"wrong last ear")


def geometry(item,feature,mode):
    pts=item["vertices"]
    n=len(pts)
    check(feature["properties"].get("name")==item["name"],"feature ID")
    raw=feature["geometry"]["coordinates"]
    check(len(raw)==1 and raw[0][0]==raw[0][-1],"unclosed source")
    scale=10**item["places"]
    original=[]
    for x,y in raw[0][:-1]:
        xy=[x*scale,y*scale]
        check(all(q==int(q) for q in xy),"grid rounding")
        if not original or xy!=original[-1]:
            original.append(xy)
    if original[0]==original[-1]:
        original.pop()
    # An omitted point must be on the original segment between its retained neighbors.
    remain=list(original)
    while len(remain)>n:
        i=next(i for i,p in enumerate(remain) if p not in pts)
        a,b,c=remain[i-1],remain[i],remain[(i+1)%len(remain)]
        check(not det(a,b,c) and all(min(x,y)<=z<=max(x,y) for x,y,z in zip(a,c,b)),"nonredundant deletion")
        remain.pop(i)
    check(pts==remain and len(set(map(tuple,pts)))==n, "altered outline")
    triangles=item["faces"]
    check(len(triangles)==n-2,"Euler count")
    outer={edge(i,(i+1)%n) for i in range(n)}
    measure=abs(sum(det((0,0),a,b) for a,b in zip(pts,pts[1:]+pts[:1])))
    total=0
    touching=defaultdict(list)
    for i,f in enumerate(triangles):
        check(len(f)==3 and all(0<=u<n for u in f),"bad triangle")
        a=det(*(pts[k] for k in f))
        check(a>0,"orientation")
        total+=a
        for u,v in combinations(f,2):
            touching[edge(u,v)].append(i)
    check(total==measure,"coverage")
    planar(pts,touching)
    ears(pts,triangles,mode)
    check(outer=={e for e,s in touching.items() if len(s)==1},"boundary")
    g=[set() for t in triangles]
    for e,values in touching.items():
        if e not in outer:
            u,v=values
            check(v not in g[u],"two shared sides")
            g[u].add(v)
            g[v].add(u)
    todo=[0]
    seen={0}
    while todo:
        x=todo.pop()
        for u in g[x]-seen:
            todo.append(u)
            seen.add(u)
    check(len(seen)==n-2 and sum(map(len,g))==2*(n-3) and max(map(len,g))<=3,"wrong topology")
    check(item["adjacency"]==list(map(sorted,g)),"wrong adjacency")
    check(all(sum(u>i for u in row)==int(i<len(g)-1) for i,row in enumerate(g)),"not a leaf order")
    # A tree's centers minimize eccentricity. Compare both encodings in case of ties.
    def rooted(u,parent):
        return "("+''.join(sorted(rooted(v,u) for v in g[u] if v!=parent))+")"
    def farthest(root):
        todo=[(root,-1,[root])]
        longest=[]
        while todo:
            a,b,path=todo.pop()
            if len(path)>len(longest):
                longest=path
            todo.extend((c,a,path+[c]) for c in g[a] if c!=b)
        return longest
    path=farthest(farthest(0)[-1])
    centers={path[(len(path)-1)//2],path[len(path)//2]}
    check(item["canonical"]==min(rooted(c,-1) for c in centers),"noncanonical tree code")
    return g


def program(p,g):
    n=len(g)
    check(type(p["inputs"]) is int and p["inputs"]==n and len(p["out"])==n,"operator shape")
    refs=[1<<j for j in range(n)]
    for op in p["ops"]:
        x,y,a,b,c=op
        check(all(type(q) is int for q in op) and a==b==c==0 and 0<=x<len(refs) and
              0<=y<len(refs) and not refs[x]&refs[y],"non-unit intermediate")
        refs.append(refs[x]|refs[y])
    for v,(x,a,b,c) in enumerate(p["out"]):
        check(all(type(v) is int for v in (x,a,b,c)) and a==b==c==0 and 0<=x<len(refs) and refs[x]==(1<<v)+sum(1<<j for j in g[v]),
              "wrong face sum")


def audit_input(item,g):
    pairs=defaultdict(list)
    for v,row in enumerate(g):
        for x,y in combinations(sorted(row|{v}),2):
            pairs[x,y].append(v)
    witnesses={p for p,owners in pairs.items() if len(owners)>1}
    check(all(list(p)==pairs[p] for p in witnesses),"unexpected square")
    check(witnesses=={edge(i,j) for i,ns in enumerate(g) for j in ns},"not the line graph")
    cover=set(item["cover"])
    check(all(type(v) is int and 0<=v<len(g) for v in cover) and len(cover)==len(item["cover"]) and all(i in cover or j in cover for i,j in witnesses),"bad cover")
    check(item["direct"]==2*len(witnesses) and item["minimum"]==item["direct"]-len(cover),"lower bound")
    for name,r in item["solutions"].items():
        program(r["program"],g)
        check(item["minimum"]<=r["cost"]==len(r["program"]["ops"])<=item["direct"], "certificate contradiction")
        if "reuses" in r:
            taken=set()
            for k,(a,b) in enumerate(r["reuses"]):
                check((a,b) in witnesses and a not in taken and b not in taken, "not a matching")
                check(r["program"]["ops"][k]==[a,b,0,0,0],"reuses differ")
                taken.update((a,b))
            check(len(taken)==2*(item["direct"]-r["cost"]),"wrong matching size")
    for key in ("leaf","first","compiled","closure","closure-reverse"):
        check(item["solutions"][key]["cost"]==item["minimum"],"missed optimum")
    for suffix in ("","-reverse"):
        check(item["solutions"]["closure"+suffix]["reuses"]==
              item["solutions"]["eight"+suffix]["reuses"],"radius difference")


def verify(folder):
    reference=json.loads((folder/"summary.json").read_bytes())
    cases=programs=0
    combined=[]
    def summarize(rows):
        stats={"methods":{}}
        for name in rows[0]["solutions"]:
            costs=[r["solutions"][name]["cost"] for r in rows]
            excess=[cost-r["minimum"] for cost,r in zip(costs,rows)]
            stats["methods"][name]=dict(cost=sum(costs),exact=excess.count(0),max_excess=max(excess))
        stats.update(meshes=len(rows),cells=sum(len(r["faces"]) for r in rows),
                     optimum=sum(r["minimum"] for r in rows),direct=sum(r["direct"] for r in rows),
                     distinct_trees=len(set(r["canonical"] for r in rows)),
                     triple_meshes=sum(max(map(len,r["adjacency"]))==3 for r in rows),different_depth=0)
        return stats
    for scale in ("110m","50m"):
        data=json.loads(Path(f"data/ne_{scale}_lakes.geojson").read_bytes(),
                        parse_int=Decimal,parse_float=Decimal)["features"]
        expect=[i for i,row in enumerate(data) if len(row["geometry"]["coordinates"])==1]
        check([j for j,v in reference["excluded"][scale]]==[i for i in range(len(data)) if i not in expect],
              "unregistered exclusion")
        for mode in ("short","long"):
            tag=scale+"-"+mode
            b=gzip.decompress((folder/(tag+".json.gz")).read_bytes())
            check(sha256(b).hexdigest()==reference["digests"][tag],"record digest")
            rows=json.loads(b)
            check([r["id"] for r in rows]==expect,"feature coverage")
            totals=Counter()
            exact=Counter()
            for r in rows:
                g=geometry(r,data[r["id"]],mode)
                audit_input(r,g)
                cases+=1
                programs+=len(r["solutions"])
                for method,x in r["solutions"].items():
                    totals[method]+=x["cost"]
                    exact[method]+=int(x["cost"]==r["minimum"])
            combined.extend(rows)
            summary=reference["panels"][tag]
            check(summarize(rows)==summary,"panel statistics")
            check(set(totals)==set(summary["methods"]) and len(totals)==19,"methods")
            for method,detail in summary["methods"].items():
                check(detail["cost"]==totals[method] and detail["exact"]==exact[method],"reported cost")
            print(tag,len(rows),"meshes, all certificates verified",flush=True)
    check(summarize(combined)==reference["combined"],"global statistics")
    check(cases==568 and programs==10792,"wrong coverage")
    print("Verified",cases,"triangulations and",programs,"complete addition programs")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("folder",type=Path,nargs="?",default=Path("results/mesh"))
    verify(p.parse_args().folder)
