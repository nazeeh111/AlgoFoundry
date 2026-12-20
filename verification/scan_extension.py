"""Reconstruct all finite-storage choices from the original counting transcript."""
from collections import Counter
from hashlib import sha256
from itertools import product
from math import comb
from pathlib import Path
from random import Random
import argparse
import json

PLAN="4862224c8851c7d1526f4eb93e2577959c204006"
PROGRAMS=sorted(product(product(range(-1,2),repeat=7),(-1,1)),key=lambda x:sum(map(abs,x[0])))
N=214326


def require(ok,what):
    if not ok:
        raise ValueError(what)


def read(path):
    return json.loads(path.read_bytes())


def decode(i):
    w,d=PROGRAMS[i//49]
    return dict(weights=list(w),direction=d,register=(i//7+1)%7,cap=(i+1)%7)


def check_state(record,ids):
    require(record["count"]==len(ids),"posterior count")
    require(record["choice"]==(decode(ids[0]) if ids else None),"posterior decision")
    require(record["indices"]==(ids if len(ids)<=1024 else None),"compatible ids")
    bits=bytearray((N+7)//8)
    for j in ids:
        bits[j//8]|=1<<(j%8)
    require(sha256(bits).hexdigest()==record["digest"],"membership digest")


def predictions(x,ids):
    result=[]
    prev=None
    for j in ids:
        if j//7!=prev:
            prev=j//7
            (a,b,c,d,e,f,g),orientation=PROGRAMS[j//49]
            bound=(j//7+1)%7
            word=list(x[::orientation])
            size=len(word)
            for depth in range(len(word)):
                u=0
                for i in range(size):
                    z=word[i]
                    u=a*u+b*z+c*abs(u)+d*abs(z)+e*abs(u+z)+f*abs(u-z)+g*(u==z)
                    if bound:
                        u=max(-bound,min(u,bound))
                    word[i]=u
                if u:
                    break
                size-=1
            else:
                depth=len(word)
        result.append(min(depth,(j+1)%7 or len(x)))
    return result


def observations(x):
    answers=[]
    for order in range(len(x)):
        pos=sum(v*comb(i,order) for i,v in enumerate(x) if v>0)
        neg=sum(-v*comb(i,order) for i,v in enumerate(x) if v<0)
        answers.append([pos,neg])
        if pos!=neg:
            return answers
    raise ValueError("unused zero example")


def intersect(ids,output,label):
    return [j for j,v in zip(ids,output,strict=True) if v==label]


def verify_phase(record,first,inputs,ordered=False):
    ids=first
    rows=sorted(inputs)
    require(record["size"]==len(rows),"pool")
    votes={x:predictions(x,ids) for x in rows}
    work=dict(votes=0,profiles=0,orders=0)
    for event in record["history"]+[None]:
        top=0
        query=None
        hist=None
        for x,v in votes.items():
            count=Counter(v)
            n=len(v)
            work["votes"]+=n
            score=sum(m*(n-m) for m in count.values())
            if score>top:
                top=score
                query=x
                hist=count
                if ordered:
                    break
        if event is None:
            require(top==0,"unresolved example")
            break
        require(top and list(query)==event["input"],"different proposed experiment")
        require([hist[i] for i in range(len(query)+1)]==event["votes"],"inconsistent vote")
        actual=observations(query)
        require(event["observations"]==actual and event["label"]==len(actual)-1,"box count")
        work["profiles"]+=1
        work["orders"]+=len(actual)
        choice=[i for i,a in enumerate(votes[query]) if a==event["label"]]
        ids=[ids[i] for i in choice]
        votes={x:[v[i] for i in choice] for x,v in votes.items()}
        check_state(event["after"],ids)
    check_state(record["after"],ids)
    require(record["cost"]==work,"acquisition cost")
    return ids


def candidate(name,baseline,old):
    # The first four selected codes have either no inverse for a
    # required output or only a single nonzero bin. The sign-ambiguous
    # absolute value code needs an explicit independent preimage test.
    out=[]
    rng=Random(int(sha256((PLAN+"/proposal-"+str(int(name[7:]) if name.startswith("random") else None))
                              .encode()).hexdigest(),16))
    for k in range(1,8):
        for amp in (-2,-1,1,2):
            if name.startswith("step"):
                code=baseline[int(name[5:])]
                weights=code["weights"]
                require(code["direction"]==-1,"reverse scan setup")
                if weights==[0]*7:
                    x=None
                elif weights==[0,-1,0,0,0,0,0]:
                    x=[0]*k+[amp*(-1)**k]
                elif weights==[0,0,0,-1,0,0,-1]:
                    # At the first site a zero or positive target is
                    # impossible, negative targets have multiple preimages.
                    x=None
                else:
                    require(weights==[1,-1,0,0,0,0,0],"unexpected weight")
                    x=[amp*(-1)**i*comb(k,i) for i in range(k+1)]
            elif name=="binomial":
                x=[amp*(-1)**i*comb(k,i) for i in range(k+1)]
            elif name=="endpoints":
                x=[amp*2**(k-1)]+[0]*(k-1)+[-amp*2**(k-1)]
            else:
                x=[0]*(k+1)
                for s in (1,-1):
                    for _ in range(abs(amp)*2**(k-1)):
                        x[rng.randrange(k+1)]+=s*(1 if amp>0 else -1)
            reason=("ambiguous" if x is None else "empty" if not any(x) else
                    "unbalanced" if sum(x) else "eligible")
            out.append(dict(depth=k,amplitude=amp,input=x,reason=reason))
    pool={tuple(p["input"]) for p in out if p["reason"]=="eligible"}
    return out,pool-old


def verify(root,previous):
    primary=read(previous/"training.json")
    source=primary["rows"]["active"]["history"]
    selected=[primary["initial"]["choice"]]+[z["after"]["choice"] for z in source]
    data=read(root/"history.json")
    require(data["plan"]==PLAN and data["width"]==N,"plan or language")
    ids=list(range(N))
    for event,teacher in zip(data["prefix"],source,strict=True):
        x=tuple(event["input"])
        require(event["input"]==teacher["input"] and
                event["label"]==teacher["label"]==len(observations(x))-1,"source replay")
        ids=intersect(ids,predictions(x,ids),event["label"])
        check_state(event["after"],ids)
    print("replayed",len(ids),flush=True)
    old={x for x in product(range(-4,5),repeat=5) if sum(x)==0 and 0<sum(map(abs,x))<=8}
    first={x for x in old if sum(map(abs,x))==2}
    ids=verify_phase(data["singles"],ids,first)
    ids=verify_phase(data["multiple"],ids,old)
    require(verify_phase(data["repeat"],ids,old)==ids and len(ids)==80,"saturation")
    print("source-only",len(ids),flush=True)
    names={f"step-{i}" for i in range(6)}|{"binomial","endpoints"}|{f"random-{i:02}" for i in range(16)}
    require(set(data["trials"])==names,"proposal controls")
    for name,trial in data["trials"].items():
        attempts,inputs=candidate(name,selected,old)
        require(attempts==trial["proposals"],"different proposals "+name)
        final=verify_phase(trial,ids,inputs)
        expected=4 if name in ("step-4","step-5","binomial") else 80 if name.startswith("step-") else 20
        require(len(final)==expected,"unexpected control count")
        if name!="step-5":
            continue
        require(verify_phase(data["ordered"],ids,inputs,True)==final,"order-dependent")
        require(read(root/"selected.json")==decode(final[0]),"selected program")
        exact=[dict(weights=[1,b,0,0,0,0,0],direction=d,register=0,cap=0)
               for b,d in product((-1,1),repeat=2)]
        require([decode(k) for k in final]==exact,"unproven survivor")
        opt=data["optimum"]
        first_test=tuple(opt["inputs"][0])
        require(opt["count"]==1 and first_test in inputs and len(ids)>len(final) and
                intersect(ids,predictions(first_test,ids),len(observations(first_test))-1)==final,
                "single-query optimum")
        require(opt["labels_checked"]==len(inputs) and
                opt["orders_checked"]==sum(len(observations(x)) for x in inputs),"retrospective cost")
        shuffled=ids
        labels=[r["label"] for r in trial["history"]]
        Random(int(PLAN,16)).shuffle(labels)
        require(labels==data["permutation"]["labels"],"wrong shuffled responses")
        for record,y in zip(trial["history"],labels):
            shuffled=intersect(shuffled,predictions(record["input"],shuffled),y)
        check_state(data["permutation"]["after"],shuffled)
    print("24 proposal streams, ordered and permuted controls and four exact unrestricted transitions verified.")


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root",type=Path,default=Path("results/scan-expanded"))
    ap.add_argument("--previous",type=Path,default=Path("results/scan"))
    a=ap.parse_args()
    verify(a.root,a.previous)
