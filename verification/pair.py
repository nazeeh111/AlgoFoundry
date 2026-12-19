"""Independent verifier for the two unrestricted teachers. Standard library only.

Reconstruct reuse from tap differences. Certify forced values with a matching
and a vertex cover. Check the fitted inequalities and the two full circuits.
"""
from collections import Counter,defaultdict
from itertools import combinations,product
from pathlib import Path
import sys
import json


def check(flag,reason):
    if not flag:
        raise ValueError(reason)


def graph(taps):
    lookup=defaultdict(list)
    for x,y in combinations(sorted(taps),2):
        lookup[y-x].append((x,y))
    groups=sorted(set(tuple(sorted(a+b)) for pairs in lookup.values()
                      for a,b in combinations(pairs,2) if not set(a)&set(b)))
    counts=Counter(x for face in groups for x in face)
    check(max(counts.values())<=2,"high multiplicity")
    adj=[set() for _ in groups]
    for i,j in combinations(range(len(groups)),2):
        m=len(set(groups[i]) & set(groups[j]))
        check(m<=1,"nonlinear")
        if m:
            adj[i].add(j)
            adj[j].add(i)
    return adj


def alpha(g,live):
    """Independence number on an induced bipartite subgraph."""
    color={}
    for i in sorted(live):
        if i in color:
            continue
        todo=[i]
        color[i]=0
        while todo:
            u=todo.pop()
            for v in g[u]&live:
                if v not in color:
                    color[v]=1-color[u]
                    todo.append(v)
                check(color[u]!=color[v],"not bipartite")
    left={u for u in live if not color[u]}
    owner={}
    def augment(u,seen):
        for v in sorted((g[u]&live)-seen):
            seen.add(v)
            if v not in owner or augment(owner[v],seen):
                owner[v]=u
                return True
        return False
    for u in sorted(left):
        augment(u,set())
    check(len(set(owner.values()))==len(owner),"invalid matching")
    reached=left-set(owner.values())
    todo=list(reached)
    while todo:
        u=todo.pop()
        for v in (g[u]&live)-reached:
            check(v in owner,"augmenting path")
            reached.add(v)
            if owner[v] not in reached:
                reached.add(owner[v])
                todo.append(owner[v])
    cover=(left-reached)|(reached-left)
    check(len(cover)==len(owner) and all((g[u]&live)<=cover for u in live-cover),
          "matching-cover disagreement")
    return len(live)-len(cover)


def forced_values(g):
    full=set(range(len(g)))
    best=alpha(g,full)
    return best,[1+alpha(g,full-g[i]-{i}) for i in range(len(g))]


def signature(g):
    # Enumerate all simple cycles by their least vertex.
    rings=[]
    for r in range(len(g)):
        todo=[(r,)]
        while todo:
            p=todo.pop()
            for v in g[p[-1]]:
                if v==r and len(p)>2 and p[1]<p[-1]:
                    rings.append(p)
                elif v>r and v not in p:
                    todo.append(p+(v,))
    touched=Counter(tuple(sorted((r[i-1],r[i]))) for r in rings for i in range(len(r)))
    check(all(k==1 for k in touched.values()),"overlapping cycles")
    check(all(len(r)==4 for r in rings),"non-square in teacher")
    result=[]
    for i,row in enumerate(g):
        d,s=len(row),sum(len(g[v]) for v in row)
        flag=0
        for r in rings:
            if i in r and d==2:
                junctions=sum(len(g[v])>2 for v in r)
                check(junctions in (1,2),"unanticipated cycle")
                flag=2+32+(128 if junctions==1 else 256)
        result.append([d,s,flag])
    return result


def expand(program,taps,best):
    poly=[Counter({0:1})]
    for a,b,x,y,z in program["ops"]:
        check(y==z==0 and 0<=a<len(poly) and 0<=b<len(poly),"bad shift or operand")
        nxt=poly[a]+Counter({j+x:v for j,v in poly[b].items()})
        check(len(nxt)<=len(taps) and max(nxt.values())==1,"duplicate")
        poly.append(nxt)
    (a,x,y,z),=program["out"]
    check(y==z==0 and 0<=a<len(poly),"bad output")
    check(Counter({k+x:v for k,v in poly[a].items()})==Counter(taps),"wrong support")
    check(len(program["ops"])==len(taps)-1-best,"missed optimum")


def passes(head,features,values):
    a,b,c,e=head["w"]
    f=[a*d+b*s+((mask>>head["obs"])&1)*(c*d+e*s) for d,s,mask in features]
    return all(v==max(values) for v,x in zip(values,f) if x==max(f))


def criterion(head):
    a,b,c,e=head["w"]
    return head["obs"]==7 and a<0 and a+6*b<0 and b+e>0 and 2*(a+c)+5*(b+e)>max(2*a+4*b,2*a+8*b)


def verify(folder):
    labels=json.loads((folder/"labels.json").read_text())
    circuits=json.loads((folder/"circuits.json").read_text())
    fits=json.loads((folder/"fits.json").read_text())
    check(len(labels)==len(circuits)==2,"two examples required")
    for i,(item,ex) in enumerate(zip(labels,circuits)):
        taps=item["taps"]
        check(taps==[row[2] for row in ex["problem"]["edges"]],"wrong taps")
        adj=graph(taps)
        best,y=forced_values(adj)
        features=signature(adj)
        check((len(taps),len(adj),best)==[(96,31,18),(99,35,18)][i],"wrong size")
        check(best==item["maximum"] and y==item["savings"] and features==item["features"],"teacher labels")
        expand(ex["program"],taps,best)
        groups=defaultdict(list)
        for f,v in zip(features,y):
            groups[tuple(f)].append(v)
        keys=[[(2,2,0),(2,8,0),(4,8,0)],[(2,4,0),(2,8,0),(2,4,162),(2,5,290)]][i]
        check(all(min(groups[k])<best for k in keys),"required unsafe type absent")
        check(min(groups[[(1,2,0),(2,5,162)][i]])==best,"guard not safe")
        print(i,"vertices",len(adj),"optimum",len(ex["program"]["ops"]),"all forced values certified")
    def test(head):
        return [passes(head,r["features"],r["savings"]) for r in labels]
    for name,target in [("forest",[True,False]),("cyclic",[False,True]),
                        ("joint",[True,True]),("reverse",[True,True])]:
        h=fits[name]["head"]
        check(test(h)==target and criterion(h)==all(target),"bad fit or misattribution")
    # Check many equality cases with exact arithmetic. The proof, not the
    # integer regression, establishes the equivalence for real weights.
    for b in range(9):
        for w in product(range(-3,4),repeat=4):
            h=dict(obs=b,w=w)
            check(all(test(h))==criterion(h),"equivalence regression")
    print("21,609 boundary probes and both fitted orders passed")


if __name__=="__main__":
    verify(Path(sys.argv[1] if len(sys.argv)>1 else "results/pair"))
