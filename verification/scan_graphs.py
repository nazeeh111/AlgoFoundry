"""Independent checks of every winning graph and its mixed-wiring obstruction.

Uses a second edge construction, derived from the incoming vertices. No
learner, generator or search procedure is imported. Each class has a
constant number of neighbors of every other class, checked at each vertex.
"""
from collections import Counter
from hashlib import sha256
from math import comb,factorial
from pathlib import Path
import argparse
import json


def read(path):
    return json.loads(path.read_bytes())


def check(flag,why):
    if not flag:
        raise ValueError(why)


def build(entry,k,m):
    # Recompute the two padded profiles without using the producer.
    r=entry["r"]
    x=[v*entry["scale"] for v in entry["primitive"]]
    check(len(x)==r+1 and sum(x)==0,"profile")
    u=[[max(0,s*j) for j in x] for s in (1,-1)]
    diff=sum((2*j-r)*q for j,q in enumerate(u[0]))
    check(diff==entry["delta"]*r,"unbalanced profile")
    for f in u:
        f[0 if diff>0 else -1]+=abs(diff)//r
        check(sum((2*j-r)*q for j,q in enumerate(f))==0 and
              all(i*q%r==0 for i,q in enumerate(f)),"bad population")
    g=sum(u[0])
    check(sum(u[1])==g and 2*(g+r)==entry["cost"],"incorrect cost")
    moments=[sum(z*comb(j,s) for j,z in enumerate(x)) for s in range(k+1)]
    check(moments[-1] and not any(moments[:-1]),"incorrect amplification order")
    # Cell identifiers are (layer, sign, input count or terminal membership).
    ranges={}
    labels=[]
    def assign(cell,count):
        if not count:
            return range(0)
        base=len(labels)
        labels.extend([cell]*count)
        ranges[cell]=range(base,base+count)
        return ranges[cell]
    left=assign((0,0,0),r)
    relay={}
    pending=[]
    for i in range(1,m+1):
        middle={}
        for s,profile in enumerate(u):
            for j,count in enumerate(profile):
                if count:
                    middle[s,j]=assign((2*i-1,s,j),count)
        if i<m:
            output=[assign((2*i,s,0),r) for s in range(2)]
        else:
            output=[list(assign((2*i,s,0),1))+list(assign((2*i,s,1),r-1)) for s in range(2)]
        prior=relay.get(i-1,[left])
        for (s,j),targets in middle.items():
            # Reconstruct the cyclic incidence from the other side. For
            # each incoming slot find the copies to which it contributes.
            for d,origins in zip((j,r-j),prior):
                if d:
                    for a,vertex in enumerate(origins):
                        pending.append((vertex,[targets[z//d] for z in range(a,len(targets)*d,r)]))
            for w in output[s]:
                pending.append((w,targets))
        relay[i]=output
    ends=[assign((2*m+1,s,0),1)[0] for s in range(2)]
    check(len(labels)==r+2+m*entry["cost"],"order")
    graph=[[] for _ in labels]
    for a,bgroup in pending:
        graph[a].extend(bgroup)
        for b in bgroup:
            graph[b].append(a)
    for s,group in enumerate(relay[m]):
        for a in group:
            graph[a].append(ends[s])
            graph[ends[s]].append(a)
    return graph,labels,ranges,ends,relay[m],moments[-1]*factorial(k)


def check_structure(rows,labels,groups,meta):
    h=sha256()
    seen={0}
    queue=[0]
    for u in queue:
        for v in rows[u]:
            check(abs(labels[u][0]-labels[v][0])==1,"bipartition")
            if v not in seen:
                seen.add(v)
                queue.append(v)
    n=len(rows)
    check(len(seen)==n,"disconnected")
    degree=Counter(map(len,rows))
    stats=dict(n=n,edges=sum(map(len,rows))//2,maximum=max(degree),
               degree=[list(r) for r in sorted(degree.items())])
    check(meta["stats"]==stats and meta["classes"]==len(groups),"graph summary")
    quotient={}
    for v,row in enumerate(rows):
        check(len(set(row))==len(row),"parallel edge")
        h.update((" ".join(str(w) for w in sorted(row))+"\n").encode())
        c=labels[v]
        counts=Counter(labels[w] for w in row)
        check(quotient.setdefault(c,counts)==counts,"not equitable")
    check(meta["graph_sha256"]==h.hexdigest(),"different exact adjacency")
    for c,row in quotient.items():
        for d,count in row.items():
            check(len(groups[c])*count==len(groups[d])*quotient[d][c],"asymmetric quotient")
    return quotient


def check_degree(values,degree):
    """Exact finite differences on a possibly nonuniform subset of nodes."""
    items={}
    for (_,_,x),v in values.items():
        check(items.setdefault(x,v)==v,"two values at one abscissa")
    pts=sorted(items.items())
    if len(pts)<=degree+1:
        return
    base=pts[:degree+1]
    denominators=[]
    for i,(x,v) in enumerate(base):
        m=1
        for j,(y,_) in enumerate(base):
            if i!=j:
                m*=x-y
        denominators.append(m)
    # Multiplying out Lagrange interpolation keeps the certificate integral.
    common=1
    for d in denominators:
        common*=d
    for x,w in pts[degree+1:]:
        numerator=0
        for i,(_,v) in enumerate(base):
            q=v*(common//denominators[i])
            for j,(y,_) in enumerate(base):
                if j!=i:
                    q*=x-y
            numerator+=q
        check(numerator==w*common,"polynomial degree exceeded")


def separation(adjacencies,groups,k,m):
    # Each generator is supported on one layer. Check the image of every
    # generator under each allowed adjacency, including crossed terminal edges.
    layers=[[c for c in groups if c[0]==j] for j in range(2*m+2)]
    times=[2*sum(k**j for j in range(i))+k**i for i in range(m+1)]
    b=times[-1]-1
    tests=[]
    for layer,keys in enumerate(layers):
        tests.append((0,{c:1 for c in keys}))
        if layer==0:
            continue
        if layer==2*m+1:
            tests.append((b+1,{keys[0]:1}))
        elif layer%2:
            t=times[layer//2]
            for j in range(1,k):
                tests.append((j*t,{c:c[2]**j for c in keys}))
            tests.extend((k*t,{c:1}) for c in keys)
        else:
            q=times[layer//2]-1
            tests.append((q,{c:1 for c in keys if c[1]==0}))
            if layer==2*m:
                tests.extend((q+2,{c:1}) for c in keys)
    def check_layer(i,vals,cost):
        if i==0:
            return
        if i==2*m+1:
            if cost<=b:
                check(len(set(vals.values()))==1,"early terminal")
        elif i%2:
            t=times[i//2]
            if cost<k*t:
                check_degree(vals,cost//t)
        else:
            q=times[i//2]-1
            if cost<q:
                check(len(set(vals.values()))==1,"early group")
            elif i==2*m and cost<b+2:
                for s in range(2):
                    check(len({v for c,v in vals.items() if c[1]==s})==1,"early split")
    terminal=[]
    for cost,z in tests:
        layer=next(iter(z))[0]
        if layer>=2*m:
            terminal.append((cost,z))
        for graph in adjacencies:
            for neighbor in (layer-1,layer+1):
                if not 0<=neighbor<len(layers):
                    continue
                values={c:sum(n*z.get(u,0) for u,n in graph[c].items()) for c in layers[neighbor]}
                check_layer(neighbor,values,cost+1)
                # For arbitrary-size sources of maximum degree k the
                # post-product span needs powers <k at A1 and constants
                # on all other layers. Each edge returns to the affine span.
                if cost==0 or layer==1 and cost<k:
                    if neighbor==1:
                        check_degree(values,1)
                    else:
                        check(len(set(values.values()))==1,"degree leak")
        for other,w in tests:
            if next(iter(w))[0]==layer:
                check_layer(layer,{c:z.get(c,0)*w.get(c,0) for c in layers[layer]},cost+other)
    differences=[]
    for ca,a in terminal:
        for cb,x in terminal:
            observables=[sum(len(groups[u])*au*sum(n*x.get(v,0) for v,n in graph[u].items())
                             for u,au in a.items()) for graph in adjacencies]
            if observables[0]!=observables[1]:
                differences.append(ca+cb+2)
    return min(differences)


def signature(x):
    value=x.to_bytes((x.bit_length()+7)//8,"big")
    return dict(bits=x.bit_length(),sha256=sha256(value).hexdigest())


def audit(case):
    entry,k,m=case["entry"],case["k"],case["modules"]
    r=entry["r"]
    graph,labels,groups,end,relay,amp=build(entry,k,m)
    check(case["degree"]==k+1 and amp==case["amplitude"],"degree or gap")
    representations=[]
    scores=[]
    # Start with aligned groups, change just two edges for the other host.
    for tag in (1,0):
        if tag==0:
            for s in range(2):
                u=relay[s][0]
                graph[u].remove(end[s])
                graph[u].append(end[1-s])
                graph[end[s]].remove(u)
                graph[end[1-s]].append(u)
        adj=check_structure(graph,labels,groups,case["graphs"][tag])
        representations.append(adj)
        def raise_edge(z):
            return {c:sum(n*z[u] for u,n in row.items()) for c,row in adj.items()}
        def total(z):
            return sum(len(groups[c])*v for c,v in z.items())
        wave={c:sum(row.values()) for c,row in adj.items()}
        for _ in range(m):
            wave=raise_edge(raise_edge({c:v**k for c,v in wave.items()}))
        score=total({c:v*v for c,v in wave.items()})
        check(signature(score)==case["graphs"][tag]["answer"],"witness evaluation")
        scores.append(score)
        for key in ("reduced_search","raw_search"):
            if key not in case:
                continue
            report=case[key]
            work=[]
            lengths=[]
            for node in report["nodes"]:
                args=node["operands"]
                check(len(args)<=2 and all(0<=j<len(work) for j in args),"straight-line program")
                value=({c:1 for c in groups} if not args else raise_edge(work[args[0]]) if len(args)==1
                       else {c:work[args[0]][c]*work[args[1]][c] for c in groups})
                size=sum(lengths[i] for i in args)+int(len(args)==1)
                check(size==node["edges"],"expanded edge count")
                work.append(value)
                lengths.append(size)
            check(total(work[-1])==report["values"][tag] and
                  lengths[-1]+1==report["order"]==case["order"],"DAG or discrepancy")
    check(scores[0]-scores[1]==2*(r-1)*amp**(2*sum(k**j for j in range(m))) and
          signature(scores[0]-scores[1])==case["gap"],"gap sign or value")
    expected=2*(k**m+2*sum(k**j for j in range(m)))+1
    check(case["order"]==separation(representations,groups,k,m)==expected,"first observable order")
    n=len(graph)
    check(("raw_search" in case)==(n<=40) and ("reduced_search" in case)==(m==1 or k<=4),
          "search coverage")
    return [n,case["order"],k+1]


def verify(root,extra,summary,bounds,partial=False):
    expected={}
    report=read(summary)
    for k,results in report.items():
        optimum=min(s["cost"] for s in results.values() if s)
        seen=set()
        for arm in ("unlimited","adaptive","steps","impulse","saturated","step-1","direct"):
            q=results[arm]
            if not q or q["cost"]!=optimum or tuple(q["primitive"]) in seen:
                continue
            seen.add(tuple(q["primitive"]))
            for m in range(1,4):
                expected[f"{int(k):02}-{arm}-{m}"]=q
    for k,row in read(bounds)["entries"].items():
        if row["best"]["cost"]<row["limit"]:
            for m in range(1,4):
                expected[f"{int(k):02}-exact-{m}"]=row["best"]
    cases={}
    for key,q in sorted(expected.items()):
        out=extra if "-exact-" in key else root
        path=out/(key+".json")
        if partial and not path.exists():
            continue
        entry=read(path)
        check(entry["entry"]==q and entry["modules"]==int(key[-1]) and entry["k"]==int(key[:2]),
              "selection mismatch")
        answer=audit(entry)
        if out==root:
            cases[key]=answer
        print(key,answer,flush=True)
    if not partial:
        check(cases==read(root/"summary.json"),"unexplained records")
        print(len(expected),"independent physical graph pairs, degree certificates and order lower bounds")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/scan-graphs"))
    p.add_argument("--extra",type=Path,default=Path("results/scan-certified"))
    p.add_argument("--summary",type=Path,default=Path("results/scan-search/summary.json"))
    p.add_argument("--bounds",type=Path,default=Path("results/scan-bound.json"))
    p.add_argument("--partial",action="store_true")
    a=p.parse_args()
    verify(a.root,a.extra,a.summary,a.bounds,a.partial)
