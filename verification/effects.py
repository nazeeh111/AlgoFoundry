"""Independent exact checks for five targets under simultaneous markings.

No import of a learner, algebra evaluator or oracle. The larger panel uses
the frozen input generator only. The mixed-edge matrix is never needed
to compute the expected answers for the two large panel sizes.
"""
from collections import Counter,defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from itertools import combinations
from pathlib import Path
from math import comb
import argparse
import gzip
import json
import runpy

SEED="2043a350149558d53da3143016e31686f03a752b"
PLAN="583c347df69560fc726d109aaef52628873cce04"
TASKS=("matching","reliability","pairs","mixture","distance")


def check(ok,msg):
    if not ok:
        raise ValueError(msg)


def read(path):
    return json.loads(Path(path).read_bytes())


def load(root,stem):
    envelope=read(root/(stem+".json"))
    data=gzip.decompress((root/(stem+".json.gz")).read_bytes())
    check(sha256(data).hexdigest()==envelope.get("sha256",envelope.get("digest")),"wrong digest")
    return envelope,json.loads(data)


def subset(p,marks,coeff):
    """Count connected subsets with required edges by their top vertex.

    For an open branch with at least one child, its own root will be
    internal when connected to a parent. With no child it becomes a leaf.
    At the top vertex exactly one child makes it a leaf. A mark below a
    branch forbids omitting it. Single edges have a separate coefficient.
    """
    a,b,d,r,s=coeff
    y=s/r
    n=len(p)
    need=[0]*n
    empty=[1]*n
    one=[0]*n
    many=[0]*n
    all_terms=0
    for i in range(n-1,-1,-1):
        if need[i]==len(marks):
            all_terms+=y*one[i]+many[i]
        j=p[i]
        if j<0:
            continue
        required=need[i]+int(i in marks)
        need[j]+=required
        branch=r*(y*empty[i]+one[i]+many[i])
        leave=int(required==0)
        many[j]=many[j]*(leave+branch)+one[j]*branch
        one[j]=one[j]*leave+empty[j]*branch
        empty[j]*=leave
    count=sum(v>=0 for v in p) if not marks else int(len(marks)==1)
    return (0 if marks else a*n)+b*count+(all_terms-r*y*y*count)*d/(s*s)


def hull(p,marks):
    """Matching differential by the minimal included subtree and outside covers."""
    n=len(p)
    adj=[set() for _ in range(n)]
    for i,j in enumerate(p):
        if j>=0:
            adj[i].add(j)
            adj[j].add(i)
    if not marks:
        # Strip active leaves in any order.
        q=[i for i in range(n) if len(adj[i])==1]
        ans=0
        while q:
            u=q.pop()
            if len(adj[u])!=1:
                continue
            v=next(iter(adj[u]))
            for t in adj[v]:
                adj[t].remove(v)
                if len(adj[t])==1:
                    q.append(t)
            adj[v].clear()
            ans+=1
        return ans
    keep=set(marks)|{p[v] for v in marks}
    removed=set()
    q=[i for i in range(n) if len(adj[i])<=1 and i not in keep]
    # Minimum cover constrained to include or omit this vertex. The
    # detached root is available to a parent when forcing it into a
    # cover makes the cost strictly larger.
    inc=[1]*n
    exc=[0]*n
    while q:
        u=q.pop()
        if u in removed:
            continue
        removed.add(u)
        if not adj[u]:
            continue
        v=next(iter(adj[u]))
        inc[v]+=min(inc[u],exc[u])
        exc[v]+=inc[u]
        adj[v].remove(u)
        if len(adj[v])<=1 and v not in keep:
            q.append(v)
    live=set(range(n))-removed
    if sum(len(adj[x]) for x in live)!=2*(len(live)-1):
        return 0
    return (-1)**len(live) if all(inc[x]==1+exc[x] for x in live) else 0


def distances(p):
    paths=[{} for _ in p]
    hist=Counter()
    for v,u in enumerate(p):
        paths[v]={v:0}
        if u>=0:
            paths[v].update({x:mask|(1<<v) for x,mask in paths[u].items()})
        for j in range(v):
            parents=paths[v].keys() & paths[j].keys()
            if parents:
                lca=max(parents)
                mask=paths[v][lca]|paths[j][lca]
                hist[mask]+=1
    return hist


def truth(p,batches):
    fields=sha256((PLAN+"/rational-mixture").encode()).digest()
    mix=tuple(Q((-1)**(1+fields[2*i]%2)*(1+fields[2*i+1]%7),i+2) for i in range(5))
    q=Q(2,3)
    rel=(0,q,-q*q,-q,-q)
    answers={k:[] for k in TASKS}
    pairs=distances(p)
    for group in batches:
        z=frozenset(group)
        mask=sum(1<<i for i in z)
        lengths=Counter()
        for x,n in pairs.items():
            if x&mask==mask:
                lengths[x.bit_count()]+=n
        answers["matching"].append(hull(p,z))
        answers["mixture"].append(subset(p,z,mix))
        answers["reliability"].append(subset(p,z,rel))
        answers["pairs"].append(sum(n*Q(3,4)**d for d,n in lengths.items()))
        answers["distance"].append(sum(n*d for d,n in lengths.items()))
    return answers


def small(path):
    meta,rows=load(path,"small")
    counts={k:defaultdict(Counter) for k in TASKS}
    seen=set()
    totals=Counter()
    for r in rows:
        p=r["parent"]
        m=len(p)-1
        children=[[] for _ in p]
        for i in range(m,0,-1):
            check(0<=p[i]<i,"input")
            children[p[i]].append(tuple(sorted(children[i])))
        seen.add(tuple(sorted(children[0])))
        sets=[[i+1 for i in range(m) if mask>>i&1] for mask in range(1<<m)]
        ref=truth(p,sets)
        bucket=[("ordinary","one","pair","higher")[min(len(row),3)] for row in sets]
        totals.update(bucket)
        for key in TASKS:
            case=r["cases"][key]
            labels=ref[key]
            check(labels==list(map(Q,case["answers"])),"independent truth "+key+" "+str(p))
            for arm,data in case["predictions"].items():
                scores=counts[key][arm]
                for j,(x,y) in enumerate(zip(data,labels,strict=True)):
                    scores[bucket[j]]+=int(Q(x)==y)
            for i in range(1,len(p)):
                target=sum(case["weights"][j]*labels[(1<<(i-1))|(1<<(j-1))]
                           for j in range(1,len(p)) if j!=i)
                check(Q(case["single"][i])==labels[1<<(i-1)] and Q(case["product"][i])==target,"product")
    check(len(rows)==len(seen)==meta["trees"]==85 and totals==meta["totals"],"small coverage")
    for key in TASKS:
        check(set(counts[key])==set(meta["correct"][key]),"missing arm")
        for k,correct in counts[key].items():
            check(correct==Counter(meta["correct"][key][k]),"incorrect result table")
        check(counts[key]["repair" if key=="distance" else "fit"]==totals,"failed task")
    print("All",sum(totals.values()),"small cases per statistic and all signed products verified")


def lake(path):
    meta,rows=load(path,"lake")
    source=read("results/edit-bench/mesh-edits.json")
    counts=Counter()
    for name,record in rows.items():
        word=source["answers"][name]
        a=record["single"]
        n=len(a)
        check(len(word)==n*(n-1)//2 and a==[0]+list(map(int,word[:n-1])),"mesh length")
        signed,plain=[0]*n,[0]*n
        hist=Counter()
        for k,(i,j) in enumerate(combinations(range(1,n),2),n-1):
            t=int(word[k])
            v=a[i]+a[j]-t
            for u,w in ((i,j),(j,i)):
                plain[u]+=v
                signed[u]+=((w*7+n)%19-9)*v
            hist[f"{min(a[i],a[j])}{max(a[i],a[j])}{t}"]+=1
        check(plain==record["rows"] and signed==record["signed"] and
              hist==Counter(record["histogram"]),"incorrect aggregate")
        counts.update(hist)
    check(set(rows)==set(source["answers"]) and len(rows)==568 and
          counts==meta["histogram"]==source["histogram"],"coverage")
    print("All",sum(counts.values()),"joint cases, per-edge rows and signed products verified")


def panel(path):
    meta,rows=load(path,"shift")
    check(meta["seed"]==SEED and len(rows)==meta["orientations"]==54,"shift seed")
    gen=runpy.run_path("algofoundry/interaction_inputs.py")["stress"]
    correct={t:Counter() for t in TASKS}
    change={t:Counter() for t in TASKS}
    physical={}
    failures={}
    count=0
    for entry,(name,rep,p,batches) in zip(rows,gen(SEED),strict=True):
        check(entry["group"]==name and entry["orientation"]==rep and entry["parent"]==p and
              entry["marks"]==batches,"shifted inputs")
        ref=truth(p,batches)
        for t in TASKS:
            scores=entry["scores"][t]
            check(set(scores)=={"early","fit","repeat","frozen","swap","classical"}|
                  ({"repair"} if t=="distance" else set()),"methods")
            check(scores["repeat"]==scores["fit"],"repeat")
            for k,values in scores.items():
                for i,(v,z) in enumerate(zip(values,ref[t],strict=True)):
                    count+=1
                    y=Q(v)
                    correct[t][k]+=int(y==z)
                    prior=physical.setdefault((name,i,t,k),y)
                    change[t][k]+=int(y!=prior)
                    if y!=z:
                        failures.setdefault(t+"/"+k,dict(group=name,root=rep,index=i,actual=str(z),model=str(y)))
    check(count==meta["predictions"]==11718,"number of predictions")
    for t in TASKS:
        arm="repair" if t=="distance" else "fit"
        print(t,dict(correct[t]))
        check(correct[t][arm]==378 and change[t][arm]==0,"target accuracy")
    return dict(correct=correct,orientation_changes=change,failures=failures,per_method=378,
                other_orientations=252,predictions=count)


if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--part",choices=["small","lake","shift","all"],default="all")
    a.add_argument("--records",type=Path,default=Path("results/interaction-small"))
    a.add_argument("--shift",type=Path,default=Path("results/interaction-shift"))
    a.add_argument("--summary",type=Path,default=Path("results/interaction-report.json"))
    a.add_argument("--create",action="store_true")
    opt=a.parse_args()
    if opt.part in ("all","small"):
        small(opt.records)
    if opt.part in ("all","lake"):
        lake(opt.records)
    if opt.part in ("all","shift"):
        outcome=panel(opt.shift)
        if opt.create:
            with opt.summary.open("x") as f:
                f.write(json.dumps(outcome,sort_keys=True,indent=2)+"\n")
        check(read(opt.summary)==outcome,"different evaluation report")
