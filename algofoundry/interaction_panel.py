"""Matched comparisons on small trees and an old, independent lake regression."""
from collections import Counter
from dataclasses import replace
from fractions import Fraction as Q
from functools import lru_cache
from hashlib import sha256
from itertools import combinations,product
from math import comb
from pathlib import Path
from time import perf_counter,process_time
import argparse
import gzip
import json
from .interaction import Algebra,encode,histogram,mv,require,dot
from .realize import parents,shape
from .learn_interactions import TASKS,write

DEFAULT=Path("results/interaction")


def read(path):
    return json.loads(Path(path).read_bytes())


def pack(path,items):
    raw=json.dumps(items,sort_keys=True,separators=(",",":")).encode()
    with path.open("xb") as f:
        with gzip.GzipFile(fileobj=f,mode="wb",filename="",mtime=0) as z:
            z.write(raw)
    return sha256(raw).hexdigest()


def root_shapes(limit):
    groups=[]
    for n in range(1,limit+1):
        found=set()
        for row in product(*(range(i) for i in range(1,n))):
            children=[[] for _ in range(n)]
            for j,k in reversed(list(enumerate(row,1))):
                children[k].append(tuple(sorted(children[j])))
            found.add(tuple(sorted(children[0])))
        groups.append(sorted(found))
    return groups


def controls(root,key):
    info=read(root/(key+".json"))
    def program(entry):
        return Algebra.from_payload(entry["model"])
    fitted=program(info["fit"])
    early=Algebra.from_payload(info["fit"]["updates"][0]["weights"])
    other=TASKS[(TASKS.index(key)+1)%len(TASKS)]
    swap=program(read(root/(other+".json"))["fit"])
    outcomes={"early":early,"fit":fitted,"repeat":program(info["restart"]),
              "frozen":replace(fitted,mark=fitted.up),
              "swap":replace(fitted,mark=swap.mark),"classical":program(info["classical"])}
    if "repair" in info:
        outcomes["repair"]=program(info["repair"])
    return outcomes


def prediction(algebra):
    # Cache only subexpressions within one evaluation of a finite panel.
    # Each state here can also be evaluated singly by Algebra.response.
    @lru_cache(None)
    def state(t):
        x=algebra.unit
        for edge,child in t:
            y=mv(algebra.mark if edge else algebra.up,state(child))
            x=algebra.forward(x,y)
        return x
    def answer(t):
        return dot(algebra.read,state(t))
    return answer


def markings(tree,m):
    j=0
    def walk(t):
        nonlocal j
        row=[]
        for child in t:
            bit=(m>>j)&1
            j+=1
            row.append((bit,walk(child)))
        return tuple(row)
    return walk(tree)


def brute(parent,mix):
    """Boolean subset oracles on the small panel, with no gluing assumptions."""
    n=len(parent)
    m=n-1
    edges=[(v,u) for v,u in enumerate(parent) if u>=0]
    covers=[sum((1<<i) for i,(v,u) in enumerate(edges) if row>>v&1 or row>>u&1)
            for row in range(1<<n)]
    loss=[]
    pairs=[]
    distance=[]
    terms=[]
    a,b,d,r,s=mix
    for group in range(1,1<<n):
        subtree=[i for i,(v,u) in enumerate(edges) if group>>v&1 and group>>u&1]
        k=len(subtree)
        if k<2 or k!=group.bit_count()-1:
            continue
        leaves=sum(sum(v in edges[i] for i in subtree)==1 for v in range(n))
        terms.append((sum(1<<i for i in subtree),d*r**(k-leaves)*s**(leaves-2)))
    mixture=[]
    for mask in range(1<<m):
        best=min(t.bit_count() for t,c in enumerate(covers) if c|mask==(1<<m)-1)
        loss.append(best)
        graph=[[] for _ in range(n)]
        for i,(v,u) in enumerate(edges):
            if not mask>>i&1:
                graph[v].append(u)
                graph[u].append(v)
        reach=length=0
        for j in range(n):
            seen={j:0}
            frontier=[j]
            for v in frontier:
                for u in graph[v]:
                    if u not in seen:
                        seen[u]=seen[v]+1
                        frontier.append(u)
            reach+=len(seen)-1
            length+=sum(seen.values())
        pairs.append(reach//2)
        distance.append(length//2)
        mixture.append(a*n+b*(m-mask.bit_count())+sum(t for support,t in terms if not support&mask))

    def expect(values,retain):
        y=list(values)
        for j in range(m):
            bit=1<<j
            for i in range(len(y)):
                if not bit&i:
                    y[i]=retain*y[i]+(1-retain)*y[i|bit]
        return y

    def difference(values):
        y=list(values)
        for i in range(1<<m):
            if i.bit_count()%2:
                y[i]=-y[i]
        for j in range(m):
            bit=1<<j
            for i in range(1<<m):
                if bit&i:
                    y[i]+=y[i^bit]
        return y
    return {key:difference(values) for key,values in
            zip(TASKS,(loss,expect(loss,Q(2,3)),expect(pairs,Q(3,4)),mixture,distance),strict=True)}


def small(root,out):
    summary=read(root/"summary.json")
    mix=tuple(map(Q,summary["mixture"]))
    models={key:controls(root,key) for key in TASKS}
    predict={k:{name:prediction(a) for name,a in arms.items()} for k,arms in models.items()}
    counts={key:{arm:Counter() for arm in models[key]} for key in TASKS}
    totals=Counter()
    records=[]
    failures={}
    shapes=root_shapes(7)
    require(list(map(len,shapes))==[1,1,2,4,9,20,48],"shape coverage")
    for n,group in enumerate(shapes,1):
        for tree in group:
            parent=parents(tree)
            truth=brute(parent,mix)
            masks=[markings(tree,i) for i in range(1<<(n-1))]
            buckets=["ordinary" if i==0 else "one" if i.bit_count()==1 else
                     "pair" if i.bit_count()==2 else "higher" for i in range(len(masks))]
            totals.update(buckets)
            cases={}
            for key in TASKS:
                labels=truth[key]
                predictions={}
                for arm,answer in predict[key].items():
                    values=[answer(t) for t in masks]
                    predictions[arm]=encode(values)
                    for i,(v,t) in enumerate(zip(values,labels,strict=True)):
                        if v==t:
                            counts[key][arm][buckets[i]]+=1
                        else:
                            failures.setdefault(key+"/"+arm,dict(parent=parent,mask=i,
                                prediction=encode(v),expected=encode(t)))
                target="repair" if key=="distance" else "fit"
                weights=[0]+[(v*13+n)%17-8 for v in range(1,n)]
                ones,vector=models[key][target].rows(parent,weights)
                for i in range(1,n):
                    expected=sum(weights[j]*labels[(1<<(i-1))|(1<<(j-1))]
                                 for j in range(1,n) if i!=j)
                    require(ones[i]==labels[1<<(i-1)] and expected==vector[i],"weighted sums")
                cases[key]=dict(answers=encode(labels),predictions=predictions,weights=weights,
                                single=encode(ones),product=encode(vector))
            records.append(dict(shape=shape(tree),parent=parent,cases=cases))
        print("through order",n,totals,flush=True)
    for key in TASKS:
        print(key,{k:sum(v.values()) for k,v in counts[key].items()},flush=True)
    summary=dict(totals=totals,correct=counts,failures=failures,trees=len(records),
                 digest=pack(out/"small.json.gz",records))
    write(out/"small.json",summary)
    for key in TASKS:
        target="repair" if key=="distance" else "fit"
        require(counts[key][target]==totals and counts[key]["fit"]==counts[key]["repeat"],
                "target predictions")
    return summary


def meshes():
    for tag in ("110m-short","110m-long","50m-short","50m-long"):
        raw=gzip.decompress(Path("results/mesh",tag+".json.gz").read_bytes())
        for rec in json.loads(raw):
            seq=[0]
            ids={0:0}
            parent=[-1]
            for v in seq:
                for u in rec["adjacency"][v]:
                    if u not in ids:
                        ids[u]=len(seq)
                        seq.append(u)
                        parent.append(ids[v])
            yield tag+"-"+str(rec["id"]),parent


def lake(root,out):
    reference=read(Path("results/edit-bench/mesh-edits.json"))
    model=Algebra.load(root/"selected.json")
    rows={}
    totals=Counter()
    for tag,p in meshes():
        n=len(p)
        word=reference["answers"][tag]
        a=[0]+list(map(int,word[:n-1]))
        w=[0]+[((j*7+n)%19)-9 for j in range(1,n)]
        y=[0]*n
        z=[0]*n
        hist=Counter()
        for pos,(i,j) in enumerate(combinations(range(1,n),2),n-1):
            d=int(word[pos])
            value=a[i]+a[j]-d
            y[i]+=value
            y[j]+=value
            z[i]+=w[j]*value
            z[j]+=w[i]*value
            hist[f"{min(a[i],a[j])}{max(a[i],a[j])}{d}"]+=1
        u,v=model.rows(p)
        u2,v2=model.rows(p,w)
        observed=histogram(u,v,p)
        require(u==a==u2 and y==v and z==v2 and Counter(observed)==hist,"mesh mismatch "+tag)
        rows[tag]=dict(single=u,rows=v,signed=v2,histogram=observed)
        totals.update(hist)
    require(set(rows)==set(reference["answers"]) and totals==reference["histogram"],"panel digest")
    write(out/"lake.json",dict(histogram=totals,graphs=len(rows),pairs=sum(totals.values()),
         single=sum(len(v["single"])-1 for v in rows.values()),digest=pack(out/"lake.json.gz",rows)))
    print(len(rows),"meshes",dict(totals),flush=True)


if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--models",type=Path,default=DEFAULT)
    a.add_argument("--out",type=Path,default=Path("build/interaction-panel"))
    a.add_argument("--timings",type=Path)
    opts=a.parse_args()
    opts.out.mkdir(parents=True,exist_ok=False)
    times={}
    for fn in [small,lake]:
        t,u=process_time(),perf_counter()
        fn(opts.models,opts.out)
        times[fn.__name__]=dict(cpu=process_time()-t,elapsed=perf_counter()-u)
    if opts.timings:
        write(opts.timings,times)
