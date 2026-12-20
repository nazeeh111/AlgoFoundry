"""Independent certificates for the least-order tree tests.

No imports from the learner, graph generator, rank search or fitted algebra.
The graph lower certificates check a pair of linear maps on a filtered
basis. The finite enumeration uses vertex centroids and equal halves.
"""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import combinations_with_replacement
from pathlib import Path
import argparse
import json


def check(ok,msg):
    if not ok:
        raise ValueError(msg)


def read(path):
    return json.loads(Path(path).read_bytes())


def multisets(total,items,start=0):
    if total==0:
        yield ()
        return
    for i in range(start,len(items)):
        w,t=items[i]
        if w>total:
            break
        for more in multisets(total-w,items,i):
            yield (t,)+more


def unrooted(limit):
    # A unique vertex centroid sees only branches with fewer than half
    # the vertices. Two centroids are connected by an equal split edge.
    rooted={1:[()]}
    branches=[(1,())]
    for n in range(2,limit//2+1):
        rooted[n]=list(multisets(n-1,branches))
        branches.extend((n,t) for t in rooted[n])
    totals=[1,1,1,2,3,6,11,23,47,106,235,551,1301,3159,7741,19320]
    for n in range(1,limit+1):
        group=list(multisets(n-1,[(w,t) for w,t in branches if 2*w<n]))
        if n%2==0:
            group.extend(a+(b,) for a,b in combinations_with_replacement(rooted[n//2],2))
        check(len(group)==totals[n-1],"unrooted count")
        yield n,group


def graph_evaluator(g):
    @lru_cache(None)
    def root(t):
        result=[1]*len(g)
        for y in t:
            child=root(y)
            for i,row in enumerate(g):
                result[i]*=sum(child[j] for j in row)
        return tuple(result)
    return lambda t:sum(root(t))


def coloring(blocks,theta):
    # Contributions to the full difference. Working directly with possible
    # vertex labels. No root-product algebra is used in this enumeration.
    def allowed(i,degree):
        q=blocks[i]
        return degree==q+1 or (theta and i==len(blocks)-1 and degree>1 and (degree-1)%q==0)
    @lru_cache(None)
    def branch(t,parent):
        if not t:
            return int(parent==0)
        return sum(value(t,j,1) for j in (parent-1,parent+1) if 0<=j<len(blocks))
    def value(t,j,extra):
        if not allowed(j,len(t)+extra):
            return 0
        out=1
        for child in t:
            out*=branch(child,j)
            if not out:
                return 0
        return out
    def evaluate(t):
        if len(t)<2:
            return 0
        return sum(value(t,j,0) for j in range(len(blocks)))
    return evaluate


def partitions(total,bound=None):
    if total==0:
        yield ()
        return
    for j in range(min(total,bound or total),0,-1):
        for tail in partitions(total-j,j):
            yield (j,)+tail


def centroid_check(limit):
    # Check the combinatorial step without algebra, over all partitions.
    count=0
    for n in range(2,limit+1):
        for pieces in partitions(n,n//2):
            w=pieces[0]
            # Sorted prefix, or start with the heaviest and take the lightest.
            j=0
            prefix=0
            while 2*(prefix+pieces[j])<=n:
                prefix+=pieces[j]
                j+=1
            if n>(2*j+1)*w:
                if 2*(w+sum(pieces[-j:]))>n:
                    check(2*sum(pieces[-j-1:])<=n and sum(pieces[-2:])>w,
                          "extra independent length")
                j+=1
            check(n<=(2*j+1)*w,"partition step")
            count+=1
    return count


def compositions(n):
    if not n:
        yield ()
        return
    for j in range(1,n+1):
        for rest in compositions(n-j):
            yield (j,)+rest


def orders(blocks):
    w=0
    for q in blocks[:-1]:
        w=q*(1+w)
    q=blocks[-1]
    return q*(1+w),(2*q+1)*(1+w)


def certificate(g,h,m):
    """Certify the threshold using the actual adjacency matrices.

    Each layer has an orthogonal basis. Its constant has cost 0. Costs
    bound the earliest rooted expression able to have a nonzero projection.
    A cost-respecting map can be verified by checking one basis at a time.
    """
    n=12*m+4
    for graph in (g,h):
        check(len(graph)==n,"host order")
        seen={0:0}
        seq=[0]
        for i in seq:
            r=graph[i]
            check(sorted(set(r))==r and 1<=len(r)<=3,"multiplicity or degree")
            for v in r:
                check(0<=v<n and v!=i and i in graph[v],"bad edge")
                if v not in seen:
                    seen[v]=1-seen[i]
                    seq.append(v)
                check(seen[v]!=seen[i],"not bipartite")
        check(len(seen)==n and Counter(map(len,graph))=={1:1,2:10,3:n-11},"not connected or wrong degrees")
    basis=[]
    first=0
    def layer(size,costs):
        nonlocal first
        basic=[(1,1),(1,-1)] if size==2 else [(1,1,1,1),(1,-1,0,0),(1,1,-1,-1),(0,0,1,-1)]
        for i,x in enumerate(basic):
            for y in basic[:i]:
                check(sum(a*b for a,b in zip(x,y))==0,"nonorthogonal")
            vec={first+j:v for j,v in enumerate(x) if v}
            basis.append((costs[i],vec))
        for i,x in enumerate(basic):
            for j,y in enumerate(basic):
                for k,z in enumerate(basic):
                    if costs[k]>costs[i]+costs[j]:
                        check(sum(a*b*c for a,b,c in zip(x,y,z))==0,"premature root product")
        first+=size
    layer(2,[0,1])
    for i in range(1,m+1):
        t=5*2**(i-1)-4
        last=2*t+3
        layer(4,[0,t,2*t,2*t])
        layer(2,[0,2*t+1])
        layer(2,[0,2*t+2])
        high=last+2 if i==m else 2*(2*t+4)+1
        layer(4,[0,high,last,high])
    layer(2,[0,last+1])
    check(first==len(basis)==n,"basis incomplete")
    earliest=[]
    for ca,a in basis:
        for cb,b in basis:
            v=[sum(x*b.get(j,0) for k,x in a.items() for j in graph[k]) for graph in (g,h)]
            if any(v):
                check(abs(ca-cb)<=1,"premature edge propagation")
            if v[0]!=v[1]:
                earliest.append(ca+cb+1)
    return min(earliest)+1


def expand(report):
    """Independent DAG expansion, with symmetric gluing at vertex zero."""
    check(report["different"] is True,"no disproof")
    ops=report["nodes"]
    edges=[]
    for i,v in enumerate(ops):
        js=v["operands"]
        check(len(js)<=2 and all(type(j) is int and 0<=j<i for j in js),"dependency")
        check(i==0 if not js else i>0,"unit duplication")
        cost=sum(edges[j] for j in js)+int(len(js)==1)
        check(cost==v["edges"],"number of edges")
        edges.append(cost)
    check(edges[-1]+1==report["order"]<=100000,"expanded order")
    graph=[[]]
    todo=[(0,len(ops)-1)]
    while todo:
        u,k=todo.pop()
        js=ops[k]["operands"]
        if len(js)==1:
            v=len(graph)
            graph.append([u])
            graph[u].append(v)
            todo.append((v,js[0]))
        else:
            todo.extend((u,j) for j in js)
    check(len(graph)==report["order"],"expansion incomplete")
    return graph


def reroot(graph,combine):
    """Compute one message per directed edge and one evaluation per root."""
    mail={}
    n=len(graph)
    for u in reversed(range(1,n)):
        parent=min(graph[u])
        mail[u,parent]=combine([mail[v,u] for v in graph[u] if v!=parent])
    for u in range(n):
        yield combine([mail[v,u] for v in graph[u]])
        for v in graph[u]:
            if v>u:
                mail[u,v]=combine([mail[z,u] for z in graph[u] if z!=v])


def rank_replay(row):
    graph=expand(row["answer"])
    sizes=row["blocks"]
    # A message comprises the subtotal from the component already
    # processed and a vector counting how many selections make this
    # vertex internal with each possible label, given its parent edge.
    for theta,target in enumerate(row["answer"]["values"]):
        def combine(items):
            # If the top vertex is a leaf, the adjacent internal vertex
            # must have label one. A lone selected edge contributes zero.
            total=sum(score+counts[0] for score,counts in items)
            counts=[]
            for i,q in enumerate(sizes):
                coeff=[1]
                for _,child in items:
                    ways=int(i==0)
                    if i:
                        ways+=child[i-1]
                    if i+1<len(sizes):
                        ways+=child[i+1]
                    coeff.append(0)
                    for j in range(len(coeff)-1,0,-1):
                        coeff[j]+=ways*coeff[j-1]
                choices=range(q,len(coeff),q) if theta and i==len(sizes)-1 else [q]
                counts.append(sum(coeff[j] for j in choices if j<len(coeff)))
                total+=sum(coeff[j+1] for j in choices if j+1<len(coeff))
            return total,counts
        observations=[v for v,_ in reroot(graph,combine)]
        check(len(observations)==len(graph) and set(observations)=={target},"wrong rank witness")
    return len(graph)


def graph_replay(row,graph,target):
    source=expand(row["answer"])
    check(max(map(len,source))<=3,"source degree")
    def combine(items):
        partial=[1]*len(graph)
        for vec in items:
            for i,r in enumerate(graph):
                partial[i]*=sum(vec[x] for x in r)
        return partial
    totals=[sum(v) for v in reroot(source,combine)]
    check(len(totals)==len(source) and set(totals)=={target},"wrong homomorphism count at a root")


def check_colors(row):
    # Use a single sorted dictionary on both graphs, without merging
    # either their vertex arrays or the two neighbor histograms.
    colors=[[0]*len(g) for g in row["hosts"]]
    hist=[]
    for _ in range(sum(map(len,colors))):
        codes=[[(c[i],tuple(sorted(Counter(c[j] for j in r).items()))) for i,r in enumerate(g)]
               for c,g in zip(colors,row["hosts"])]
        ids={x:i for i,x in enumerate(sorted(set(codes[0]+codes[1])))}
        colors=[[ids[x] for x in side] for side in codes]
        hist.append(len(ids))
        if sorted(colors[0])!=sorted(colors[1]):
            break
    check(hist==row["refinement"] and len(hist)==4*row["m"]+1,"incorrect color history")


def graph_check(data):
    for row in data:
        m=row["m"]
        g,h=row["hosts"]
        bound=certificate(g,h,m)
        target=10*2**m-7
        check(bound==row["answer"]["order"]==target,"size threshold")
        # Cyclic list of edge pairs for the two hosts, distinct from
        # computing a rooted homomorphism by child lists.
        totals=[]
        for graph in (g,h):
            links=[(u,v) for u,r in enumerate(graph) for v in r if u<v]
            def lift(x):
                z=[0]*len(x)
                for i,j in links:
                    z[i]+=x[j]
                    z[j]+=x[i]
                return z
            x=lift([1]*len(graph))
            for _ in range(m):
                x=[v*v for v in x]
                for _ in range(4):
                    x=lift(x)
            totals.append(sum(v*v for v in x))
            graph_replay(row,graph,totals[-1])
            # Execute the actual compressed test found in numeric search.
            states=[]
            sizes=[]
            for v in row["answer"]["nodes"]:
                args=v["operands"]
                check(len(args)<=2 and all(0<=j<len(states) for j in args),"malformed DAG")
                size=1 if not args else sizes[args[0]]+1 if len(args)==1 else sum(sizes[i] for i in args)-1
                check(size==v["edges"]+1,"DAG size")
                y=[1]*len(graph) if not args else lift(states[args[0]]) if len(args)==1 else [
                    a*b for a,b in zip(*(states[i] for i in args))]
                states.append(y)
                sizes.append(size)
            check(sum(states[-1])==totals[-1] and sizes[-1]==target,"DAG output")
        gap=2**(m+1)-1
        check(row["gap_exponent"]==gap and totals[1]-totals[0]==1<<gap,"count gap")
        check(totals==row["answer"].get("values",totals),"stored count")
        check(row["count_digests"]==[sha256(v.to_bytes((v.bit_length()+7)//8,"big")).hexdigest()
                                     for v in totals],"digest")
        check_colors(row)
        print(len(g),"vertices per host. Independent attainable lower bound",bound,flush=True)


def run(path,hosts):
    results=read(path)
    data=read(hosts)
    check([x["m"] for x in results]==list(range(1,len(results)+1)) and
          [x["m"] for x in data]==list(range(1,len(data)+1)),"missing row")
    graph_check(data)
    rooted=0
    for z in results:
        rooted+=rank_replay(z)
        n=z["m"]
        check(sum(z["blocks"])==n and all(j>0 for j in z["blocks"]),"block total")
        _,d=orders(z["blocks"])
        check(d==z["edge_bound"]==z["answer"]["order"]-1 and z["answer"]["values"][1]-
              z["answer"]["values"][0]==1,"attainment")
        if n<=18:
            pairs=[orders(row) for row in compositions(n)]
            check(max(x for x,y in pairs)==z["word_bound"] and max(y for x,y in pairs)==d,"integer composition")
    print(rooted,"rank witness roots and",sum(z["answer"]["order"] for z in data),"host witness roots verified")
    print(centroid_check(36),"integer partitions checked",flush=True)
    pairs=[(coloring(z["blocks"],False),coloring(z["blocks"],True),z["answer"]["order"]) for z in results[:4]]
    pairs.append((graph_evaluator(data[0]["hosts"][0]),graph_evaluator(data[0]["hosts"][1]),13))
    singles=0
    for n,group in unrooted(16):
        singles+=len(group)
        for a,b,limit in pairs:
            if n<=limit:
                differences=[b(t)-a(t) for t in group]
                check(all(x==0 for x in differences) if n<limit else max(differences)>0,"earlier discrepancy")
    print(singles,"unrooted trees through 16. Exact thresholds 4, 7, 11, 16 and the first host threshold 13.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--radius",type=Path,default=Path("results/radius.json"))
    parser.add_argument("--hosts",type=Path,default=Path("results/hosts.json"))
    args=parser.parse_args()
    run(args.radius,args.hosts)
