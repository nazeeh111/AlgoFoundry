"""Verify the blind comparison using ordinary experiments through seven vertices.

No import of the solver, its feature extraction or the weighted span search.
All arithmetic for correctness is over integers and exact fractions.
"""
from collections import Counter,defaultdict
from fractions import Fraction as Q
from functools import lru_cache
from hashlib import sha256
from itertools import product,combinations
from math import prod,comb
from pathlib import Path
import argparse
import gzip
import json
import runpy

HERE=Path(__file__).parent
W=runpy.run_path(str(HERE/"law_weights.py"))
T=runpy.run_path(str(HERE/"witnesses.py"))
SEED="26979764a0ea468c4f9d9dc5596b9538d5e05bca"
get,check=W["get"],W["check"]
GROUPS=("split","tangent","rotation","star-only","path-only","reversal","outside","hardest")
ARMS={"final","initial","stage32","stage64","stage75","stage76","stage80","stage96","stage128",
      "aligned80","aligned160","raw","direct","order_only","formula","fork","path","smaller","repeat","shuffled"}


def decode(x):
    return tuple(map(decode,x)) if isinstance(x,list) else Q(x) if isinstance(x,str) else x


def load(path):
    raw=gzip.decompress(path.read_bytes())
    return json.loads(raw),sha256(raw).hexdigest()


def adjacency(text):
    n,edges=W["positions"](text)
    p=[-1]*n
    for u,v in edges:
        p[v]=u
    return tuple(p)


def orient(t):
    p=[]
    def build(v,i):
        j=len(p)
        p.append(i)
        for child in v:
            build(child,j)
    build(t,-1)
    return tuple(p)


@lru_cache(None)
def pieces(p,marks):
    # Enumerate by vertex selections instead of edge subsets.
    n=len(p)
    parts=Counter()
    for k in range(3,n+1):
        for vertices in combinations(range(n),k):
            edges=[(i,j) for i,j in enumerate(p) if i in vertices and j in vertices]
            if len(edges)!=k-1 or not all((v,p[v]) in edges for v in marks):
                continue
            deg=Counter(x for pair in edges for x in pair)
            keys=sorted(i for i,v in deg.items() if v>=2)
            ids={u:i for i,u in enumerate(keys)}
            interior=tuple((ids[i],ids[j]) for i,j in edges if i in ids and j in ids)
            pinned=tuple({ids[x] for x in keys for y in vertices if deg[y]==1 and (p[x]==y or p[y]==x)})
            parts[(interior,pinned,tuple(deg[x] for x in keys))]+=1
    return parts


def amplitude(task,a,b):
    s=task["square"]
    c,d=task["weights"]
    r,u=task["path"]
    t,v=task["branch"]
    # Binomial expansion at a formal element satisfying x^2=s.
    return sum(comb(a,i)*comb(b,j)*r**(a-i)*t**(b-j)*u**i*v**j*
               s**((i+j)//2)*[c,d][(i+j)%2] for i in range(a+1) for j in range(b+1))


def truth(task,p,marks=()):
    n=len(p)
    a,b=task["offsets"]
    val=n*a+(n-1)*b if not marks else int(len(marks)==1)*b
    for (interior,pinned,degrees),howmany in pieces(p,tuple(marks)).items():
        if task["kind"]=="outside":
            # Internal labels interact only over internal edges.
            weights=task["products"]
            coupling=task["operator"]
            block=0
            for colors in product((0,1),repeat=len(degrees)):
                if any(colors[i] for i in pinned):
                    continue
                scalar=prod(weights[c]**(z-2) for c,z in zip(colors,degrees))
                block+=scalar*prod(coupling[colors[i]+colors[j]] for i,j in interior)
        else:
            block=amplitude(task,len(interior),sum(d-2 for d in degrees))
        val+=howmany*block
    return val


def dot(x,y):
    return sum(a*b for a,b in zip(x,y,strict=True))


def run_algebra(payload):
    n=payload["rank"]
    check(n in (3,4),"invalid model order")
    e,read,prod,up,marked,gram=(decode(payload[t]) for t in ("unit","read","product","up","mark","gram"))
    def combine(x,y):
        return tuple(sum(v*w*z for j,w in enumerate(x) if w for k,z in enumerate(y)
                         if z and (v:=block[j][k])) for block in prod)
    basis=[tuple(int(i==j) for j in range(n)) for i in range(n)]
    check(e==basis[0] and read[1]==1,"presentation")
    for i,x in enumerate(basis):
        check(combine(e,x)==x,"unit law")
        c=basis[1]
        check(gram[1][1]==0 and tuple(row[1] for row in up)==c,"detached unit extension")
        check(combine(c,x)==tuple(gram[1][i]*a for a in c),"detached unit product")
        for j,y in enumerate(basis):
            check(combine(x,y)==combine(y,x) and dot(read,combine(x,y))==gram[i][j],"bilinear form")
            check(sum(gram[i][k]*up[k][j] for k in range(n))==
                  sum(gram[j][k]*up[k][i] for k in range(n)),"self-adjoint lift")
            check(marked[i][j]==up[i][j]-int(i==0)*gram[1][j]-int(i==1)*read[j],"finite difference")
            for z in basis:
                check(combine(combine(x,y),z)==combine(x,combine(y,z)),"associativity")
    def run(p,marks=()):
        states=[e]*len(p)
        for j in reversed(range(1,len(p))):
            op=marked if j in marks else up
            vector=tuple(dot(r,states[j]) for r in op)
            states[p[j]]=combine(vector,states[p[j]])
        return dot(read,states[0])
    return run


def inspect_case(data,source,profiles,weights):
    task=data["task"]
    ordinary={p:truth(task,p) for _,group in T["unrooted"](7) for p in map(orient,group)}
    check(len(ordinary)==25,"free-tree coverage")
    actual=tuple(truth(task,adjacency(q)) for q in source)
    check(actual not in profiles,"training profile reused")
    instances=data["results"]
    check(set(instances)==ARMS,"arm identity")
    check(instances["final"]==instances["formula"]==instances["aligned160"],"different final actions")
    check(instances["stage75"]==instances["stage32"]==instances["stage64"]==
          instances["aligned80"]==instances["shuffled"]==instances["smaller"]==instances["repeat"],
          "unexpected use of unlearned rule")
    # An attempted substitution prefetches its arguments before falling
    # back. The plain ordering control can request the same set in a
    # different order. Keep the actual lists in the released records.
    def completed(rec):
        return dict(rec,history=sorted(rec["history"],key=lambda row:row["tree"]))
    check(completed(instances["stage75"])==completed(instances["order_only"]),
          "different final control information")
    check(instances["stage75"]["history"][:8]==instances["stage76"]["history"][:8],
          "different evidence under eight observations")
    check(all(instances[k]==instances["final"] for k in ["stage76","stage80","stage96","stage128"]),
          "different identified expression")
    unique={}
    observed={}
    p8=(-1,0,0,1,1,3,4,5)
    marks=[(),(2,),(1,2),(3,4,6),(1,2,3,4,5,6,7)]
    expected=[truth(task,p8,x) for x in marks]
    for name,r in instances.items():
        key=json.dumps(r["model"],sort_keys=True)
        if key not in unique:
            model=run_algebra(r["model"])
            bad=min((len(p) for p,y in ordinary.items() if model(p)!=y),default=None)
            marked=[model(p8,x) for x in marks]
            unique[key]=(bad,marked)
        bad,edits=unique[key]
        check(decode(r["edits"])==tuple(edits),"edited record")
        check(bad is not None or edits==expected,"incorrect transferred difference")
        check(r["valid"]==(bad is None),"equivalence result")
        check(r["proof"].get("order")==bad,"minimum discrepancy")
        check(r["labels"]==len(r["history"])<=10 and r["capped"]==(r["labels"]>8)
              and r["at_eight"]==(bad is None and r["labels"]<=8),"budget")
        inputs=set()
        for row in r["history"]:
            t=row["tree"]
            if t not in observed:
                observed[t]=truth(task,adjacency(t))
            check(t not in inputs and row["value"]==observed[t] and len(t)<=14,"invalid observation")
            inputs.add(t)
        for item in r["predictions"]:
            x=decode(item["inputs"])
            if len(x)==6:
                # Re-evaluate the learned weights in their full feature dictionary.
                a=W["products"](x,3)
                b=W["products"](x,2)
                y=Q(dot(a,weights[:len(a)]),dot(b,weights[len(a):]))
                check(y==Q(item["predicted"]),"wrong expression value")
    return len(unique)


def prior():
    counts=defaultdict(Counter)
    for p,q in product(range(1,6),repeat=2):
        for x,y,z in product(range(-5,6),repeat=3):
            if x==y:
                continue
            a,b=p*x+q*y,(p+q)*z
            counts[p+q,a,b]["path"]+=1
            counts[p+q,b,a]["fork"]+=1
    return counts


def verify_policy(records,models):
    original=get(models/"policies.json")["records"]
    train={tuple(r["statistics"][2:]) for r in original}
    trained=get(models/"order.json")
    weights={k+"-"+t:v for k,r in trained.items() for t,v in r["weights"].items()}
    probabilities=prior()
    report={}
    for family,section in records.items():
        fresh=Counter()
        totals=Counter()
        seen=Counter()
        labels=Counter()
        for row in section["rows"]:
            a,b,d,u,v=row["prefix"]
            aa,bb=row["norms"]
            check((d*aa!=u*u)+(d*bb!=v*v)==1,"two-way test")
            correct="path" if d*aa!=u*u else "fork"
            check(correct==row["answer"],"test label")
            f=W["policy_features"](row["prefix"])
            moves={k:("path" if dot(vv,f)>=0 else "fork") for k,vv in weights.items()}
            small="path" if abs(u)<=abs(v) else "fork"
            h=probabilities.get((d,u,v))
            mode="path" if h and h["path"]>=h["fork"] else "fork" if h else small
            moves.update(path="path",fork="fork",smaller=small,larger="path" if abs(u)>=abs(v) else "fork",prior=mode)
            check("".join("1" if moves[k]=="path" else "0" for k in sorted(moves))==row["moves"],"wrong policy move")
            hit=(d,u,v) in train
            seen[hit]+=1
            labels[correct]+=1
            for k,x in moves.items():
                totals[k]+=int(x==correct)
                if not hit:
                    fresh[k]+=int(x==correct)
        check(dict(totals)==section["counts"] and labels==dict(path=128,fork=128),"policy totals")
        report[family]=dict(unseen=seen[False],overlap=seen[True],fresh=fresh)
    return report


def verify(folder,models,partial=False):
    source=get(models/"profiles.json")
    profiles={tuple(r["observed"]) for r in source["items"]}
    weights=get(models/"selected.json")["weights"]
    meta=get(folder/"inputs.json")
    check(meta["seed"]==SEED,"unexpected seed")
    totals=defaultdict(lambda:defaultdict(Counter))
    digests={}
    count=0
    found=0
    for group in GROUPS:
        for i in range(2 if group=="hardest" else 16):
            name=group+"-"+str(i).zfill(2)
            path=folder/(name+".json.gz")
            if partial and not path.exists():
                continue
            data,digests[name]=load(path)
            check(data["tag"]==name and data["task"]["kind"]==("outside" if group=="hardest" else group),"case")
            count+=inspect_case(data,source["shapes"],profiles,weights)
            found+=1
            for k,r in data["results"].items():
                for t in (group,"all"):
                    totals[t][k].update({f:int(r[f]) for f in ("labels","valid","at_eight","capped")})
        print(group,found,"checked",flush=True)
    if partial:
        return
    method,digests["policy"]=load(folder/"policy.json.gz")
    report=verify_policy(method,models)
    summary=get(folder/"summary.json")
    check(len(method)==6 and summary==dict(totals=totals,policy={k:r["counts"] for k,r in method.items()},
                                           sha256=digests),"different totals")
    check(found==114,"coverage")
    print(found,"tasks",count,"task-specific distinct presentations, all 25 free trees and capped results verified")
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--models",type=Path,default=Path("results/laws"))
    p.add_argument("--folder",type=Path,default=Path("results/law-output"))
    p.add_argument("--partial",action="store_true")
    p.add_argument("--overlap",type=Path,default=Path("results/law-overlap.json"))
    p.add_argument("--create",action="store_true")
    args=p.parse_args()
    result=verify(args.folder,args.models,args.partial)
    if result is not None:
        if args.create:
            with args.overlap.open("x") as f:
                f.write(json.dumps(result,sort_keys=True,indent=2)+"\n")
        check(get(args.overlap)==result,"prefix overlap")
