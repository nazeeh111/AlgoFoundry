"""Check query results, identifiability, symbolic weights and policy optimization.

Standard library only. Exact nonzero minor certificates and a symbolic
identity suffice for the final formula. No training package is imported.
"""
from collections import Counter
from itertools import combinations,combinations_with_replacement
from math import exp,prod,sqrt,isclose
from hashlib import sha256
from pathlib import Path
import argparse
import gzip
import json
import random

PLAN="fb28f27609bba67c211e21864e12152426a4c356"
COORDINATES=("a","b","c","d","e","f")
SEEDS=(101,211,307,401,503)


def check(ok,reason):
    if not ok:
        raise ValueError(reason)


def get(path):
    return json.loads(Path(path).read_bytes())


def packed(file,digest):
    raw=gzip.decompress(file.read_bytes())
    check(sha256(raw).hexdigest()==digest,"history digest "+str(file))
    return json.loads(raw)


def positions(shape):
    path=[]
    pairs=[]
    j=0
    for bit in shape:
        if bit=="(":
            if path:
                pairs.append((path[-1],j))
            path.append(j)
            j+=1
        else:
            check(bit==")","invalid shape")
            path.pop()
    check(not path and len(pairs)==j-1,"invalid forest")
    return j,pairs


def supports(shape):
    n,edges=positions(shape)
    result=Counter()
    for j in range(3,n+1):
        for row in combinations(range(n),j):
            inside=[e for e in edges if e[0] in row and e[1] in row]
            if len(inside)==j-1:
                leaves=sum(sum(i in e for e in inside)==1 for i in row)
                result[j-1-leaves,leaves-2]+=1
    return n,result


def score(pair,source):
    n,rows=pair
    return source[0]*n+source[1]*(n-1)+sum(q*w*x**a*y**b for w,x,y in source[2:]
                                         for (a,b),q in rows.items())


def products(x,k):
    return [prod(t) for t in combinations_with_replacement(x,k)]


def minor(rows):
    """Independent row elimination. A nonzero minor modulo a prime is
    also a nonzero integer minor. Upper bounds use real annihilators."""
    prime=1000003
    pivots={}
    for row in rows:
        u=[x%prime for x in row]
        for i in range(len(u)):
            a=u[i]
            if not a:
                continue
            if i in pivots:
                u[i:]=[(b-a*q)%prime for b,q in zip(u[i:],pivots[i],strict=True)]
            else:
                scale=pow(a,-1,prime)
                pivots[i]=[b*scale%prime for b in u[i:]]
                break
        yield len(pivots)


def formula(model):
    terms=products_of_symbols(len(COORDINATES),3)
    terms+=["-"+s+"g" for s in products_of_symbols(len(COORDINATES),2)]
    weights={k:v for k,v in zip(terms,model["weights"],strict=True) if v}
    # Cross-multiplied two-by-two determinant formula on a,b,c,d,e,f -> g.
    want={"adf":1,"bcf":-1,"bde":-1,"cce":1,"-acg":1,"-bbg":-1}
    check(weights==want,"learned expression differs from rational identity")
    print("Learned identity",weights)


def products_of_symbols(n,k):
    return ["".join(t) for t in combinations_with_replacement(COORDINATES[:n],k)]


def span_certificate(space,rows,width,count):
    """Check both inclusions without assuming independence from the fit.

    Columns indexed by the surviving free variables form a nonsingular
    diagonal submatrix after permutation and scaling. Matching the
    nullity bound from modular minors proves equality of the spaces.
    """
    check(len(space)==count,"wrong number of basis vectors")
    check(all(len(v)==width and all(type(x) is int for x in v) for v in space),
          "invalid integer basis")
    private=set()
    for column in zip(*space):
        support=[i for i,v in enumerate(column) if v]
        if len(support)==1:
            private.add(support[0])
    check(len(private)==count,"missing private pivot in space")
    for v in space:
        support=[(i,w) for i,w in enumerate(v) if w]
        for row in rows:
            check(sum(w*row[i] for i,w in support)==0,"nonzero basis residual")


def verify_fit(folder):
    data=get(folder/"profiles.json")
    check(data["plan"]==PLAN and len(data["items"])==160,"training seed or length")
    tables=list(map(supports,data["shapes"]))
    profiles=data["items"]
    for rec in profiles:
        source=rec["source"]
        check([score(s,source) for s in tables]==rec["observed"],"incorrect training score")
        projected=[sum(w*x**i*y**j for w,x,y in source[2:]) for j in range(2) for i in range(4-j)]
        check(projected==rec["coefficients"],"training transformation")
    for name,n,k,rank in (("connected",6,3,76),("raw",8,3,155),("smaller",6,2,27),
                           ("shuffled",6,3,77),("repeat",6,3,16)):
        record=get(folder/(name+".json"))
        snapshots=packed(folder/(name+".json.gz"),record["sha256"])
        check(set(snapshots)==set(record["versions"]),"missing checkpoint")
        rows=[]
        for j in range(len(profiles)):
            p=profiles[j%16 if name=="repeat" else j]
            if name=="raw":
                x,y=p["observed"][:8],p["observed"][8]
            else:
                x,y=p["coefficients"][:6],p["coefficients"][6]
            if name=="shuffled":
                y=profiles[record["shuffle"][j]]["coefficients"][6]
            rows.append(products(x,k)+[-y*a for a in products(x,k-1)])
        width=len(rows[0])
        ranks=[0,*minor(rows)]
        check(ranks[-1]==rank and [h["left"] for h in record["history"]]==
              [width-r for r in ranks[1:]],"rank lower bound or log")
        for token,s in snapshots.items():
            j=int(token)
            v=record["versions"][token]
            space=s.pop("space")
            span_certificate(space,rows[:j],width,width-ranks[j])
            check(s["weights"]==(space[0] if len(space)==1 else None),"wrong single direction")
            check(s==v and s["observations"]==j and s["remaining"]==width-ranks[j],"snapshot fields")
            if v["weights"] is not None:
                w=v["weights"]
                check(any(w) and all(sum(a*b for a,b in zip(w,row,strict=True))==0 for row in rows[:j]),
                      "nonzero residual at checkpoint "+token)
        if name=="connected":
            selected=get(folder/"selected.json")
            check(selected==record["versions"]["160"]==get("model/law.json"),"formula export")
            formula(selected)
            check(record["versions"]["76"]["weights"]==selected["weights"],"change after identification")
        print(name,"width",width,"final rank",rank,"dimension",width-rank,flush=True)


def policy_features(row):
    _,_,x,y,z=row
    return [1,y/(1+abs(y))-z/(1+abs(z)),abs(y)/(1+abs(y))-abs(z)/(1+abs(z)),
            x*y/(1+abs(x*y))-x*z/(1+abs(x*z)),y*y/(1+y*y)-z*z/(1+z*z),
            (abs(y)-abs(z))/(1+abs(y)+abs(z)),(y-z)/(1+abs(y)+abs(z))]


def verify_policy(folder):
    data=get(folder/"policies.json")
    tables=list(map(supports,data["shapes"]))
    records=data["records"]
    check(len(records)==1024 and sum(s["answer"] for s in records)==512,"policy balance")
    for r in records:
        p=r["source"]
        check([score(t,p) for t in tables]==r["observed"],"policy measurement")
        stats=[p[0],p[1],sum(a for a,b,c in p[2:]),sum(a*b for a,b,c in p[2:]),
               sum(a*c for a,b,c in p[2:])]
        check(stats==r["statistics"],"order features")
        check(r["answer"]==int(p[2][1]!=p[3][1])==int(p[2][2]==p[3][2]),"order event")
    trained=get(folder/"order.json")
    peak=0
    for seed in SEEDS:
        rec=trained[str(seed)]
        archive=packed(folder/("steps-"+str(seed)+".json.gz"),rec["sha256"])
        rng=random.Random(int(sha256((PLAN+"/weights-"+str(seed)).encode()).hexdigest(),16))
        w=[rng.gauss(0,.05) for _ in range(7)]
        check(w==rec["weights"]["0"],"wrong initial policy")
        for j,((action,observed),r) in enumerate(zip(archive,records,strict=True)):
            feature=policy_features(r["statistics"])
            z=sum(v*q for v,q in zip(w,feature))
            check((z>=0)==(action=="path"),"policy choice changed")
            err=r["answer"]-1/(1+exp(-z))
            eta=.16/sqrt(1+j/192)
            w=[v+eta*(err*q-.002*v) for v,q in zip(w,feature)]
            peak=max(peak,max(abs(u-v) for u,v in zip(w,observed,strict=True)))
            check(peak<1e-12,"logistic fit")
            if str(j+1) in rec["weights"]:
                check(rec["weights"][str(j+1)]==observed,"policy snapshot differs")
    selected=get(folder/"order-selected.json")
    check(selected==get("model/query-order.json")==dict(seed=101,steps=1024,weights=trained["101"]["weights"]["1024"]),
          "order export")
    print(len(records)*len(SEEDS),"policy updates. Maximum residual",peak)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path,nargs="?",default=Path("results/laws"))
    args=p.parse_args()
    verify_fit(args.folder)
    verify_policy(args.folder)
