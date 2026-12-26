"""Independent audit of the width-two ranking learner.

Reconstruct measurements from physical certificates. Expand every
pairwise score crossing inside each surviving interval. Rebuild the
logistic fits and minimize the resulting rectangle sum using compressed
arrays. No search, scoring or training implementation is imported.
"""
from argparse import ArgumentParser
from collections import defaultdict
from fractions import Fraction as F
from hashlib import sha256
from itertools import combinations
from math import gcd
from pathlib import Path
import json
import runpy
import numpy as np

field=runpy.run_path(str(Path(__file__).with_name("field_panel.py")))
check,read,dot,Replay=(field[k] for k in ("check","read","dot","Replay"))
TOP=65535
INIT={n:[int(i==9) for i in range(48)] for n in ("keep","finish")}
TAGS=field["impl"]["GROUPS"]+(("heat",),("aperture",))
METHODS=("binary","mixed","binary-direct","binary-all","continuous",
         "binary-reversed","inverted","shared","binary-last")


def token(a):
    return sha256(json.dumps(a,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def stock():
    data=read(Path("results/correction-inputs.json"))
    source=read(Path("results/correction/references.json"))
    refs={}
    for item,ref in zip(data,source,strict=True):
        doc=ref["proof"]
        check(item==dict(key=ref["key"],spec=doc["spec"],bits=doc["bits"]),"old reference")
        refs[ref["key"]]=doc
    for key in field["keys"](False):
        row=read(Path("results/fields/cases")/(key+".json"))
        data.append(dict(key=key,spec=row["spec"],bits=row["reference"]["bits"]))
        refs[key]=dict(row["reference"],spec=row["spec"])
    check(len(data)==len(refs)==1071,"distinct cases")
    return token(data),refs


def path(n):
    return tuple(int(z) for z in format(n,"b")[1:])


def simple(row):
    d=gcd(*row)
    check(d>0,"zero model")
    return [v//d for v in row]


def quantize(x):
    k=max(0,round(10000000*float(x)))
    return round(F(10**10*k,10000000+k))


class Independent:
    """Reuse physical verification work, but keep each demand trace separate."""
    def __init__(self,impl):
        self.impl=impl
        self.h=impl.h
        self.saved={}

    def value(self,n):
        if n not in self.saved:
            _,_,raw,price=self.impl.expand(path(n>>1))
            for k in (0,1):
                self.saved[n//2*2+k]=tuple(quantize(v) for v in list(price[k])+list(raw[k]))
        return self.saved[n]

    def trial(self,n):
        return self.impl.trial(path(n))


class Book:
    def __init__(self,case,key):
        self.case=case
        self.key=key
        self.h=case.h
        self.visited=set()
        self.outcomes={}

    def observe(self,i):
        self.visited.add(i//2)
        return self.case.value(i)

    def price(self,i):
        check(i.bit_length()==self.h+1,"nonterminal")
        if i not in self.outcomes:
            self.outcomes[i]=self.case.trial(i)
        return self.outcomes[i]


def children(parents):
    return [2*w+b for w in sorted(parents) for b in (0,1)]


def walk(book,model,training=False):
    last=[]
    calls=[]
    parents=[1]
    def priority(node):
        return (dot(book.observe(node),model["finish" if node>>book.h else "keep"]),node)
    def greedy(i):
        while i<1<<book.h:
            i=min((2*i,2*i+1),key=priority)
        return i
    for level in range(1,book.h+1):
        group=children(parents)
        parents=sorted(group,key=priority)[:2]
        if training and (level>1 or book.h==1):
            # Complete all contenders independently. Deduplicate only
            # after the full mapping is known.
            witnesses=[greedy(i) for i in group]
            calls.append(dict(nodes=group,winners=parents,witness=witnesses))
    if not training:
        return tuple(parents)
    required=sorted({i for r in calls for i in r["witness"]})
    check(len(required)==2*book.h,"admission prices")
    for i in required:
        book.price(i)
    for record in calls:
        for (i,a),(j,b) in combinations(zip(record["nodes"],record["witness"]),2):
            u,v=book.price(a),book.price(b)
            price=lambda d:float(d["loss"])/(1+float(d["loss"]))
            fail=lambda d:int(d["loss"]>1)
            diff=[x-y for x,y in zip(book.observe(i),book.observe(j),strict=True)]
            last.append((i>>book.h==1,diff,fail(u)-fail(v),price(u)-price(v)))
    return calls,last


def derive(rows,tag):
    proposal={}
    counts=[]
    for label in ("keep","finish"):
        x=[]
        y=[]
        for last,features,bit,q in rows:
            if tag!="shared" and last!=(label=="finish"):
                continue
            val=q if tag=="continuous" else bit+q if tag=="mixed" else -bit if tag=="inverted" else bit
            if val:
                x.append(features)
                y.append(val)
        counts.append(len(x))
        if not x:
            proposal[label]=INIT[label]
            continue
        model=np.zeros(48,dtype=float)
        X=np.array(x,dtype=float)/1e10
        weights=np.abs(y)
        truth=(np.array(y)>0).astype(float)
        for _ in range(12):
            pred=1/(1+np.exp(-np.clip(X@model,-32.,32.)))
            grad=X.T@(weights*(pred-truth))+model*.01
            matrix=X.T@(X*(pred*(1-pred)*weights)[:,None])+.01*np.eye(48)
            step=np.linalg.solve(matrix,grad)
            model-=step
            if np.linalg.norm(step,np.inf)<1e-7:
                break
        size=np.linalg.norm(model,1)
        proposal[label]=simple(np.rint(model/size*1e6).astype(int).tolist()) if size else INIT[label]
    return proposal,counts


def length(w):
    return sum(map(abs,w))


def blend(a,b,t):
    return simple([(TOP-t)*u*length(b)+t*v*length(a) for u,v in zip(a,b,strict=True)])


def layer(group,a,b,book,lo,hi,final):
    lines={}
    for i in group:
        row=book.observe(i)
        left=dot(a,row)*length(b)
        right=dot(b,row)*length(a)
        lines[i]=(left*TOP,right-left)
    cuts={lo,hi+1}
    for (u,v),(h,k) in combinations(lines.values(),2):
        if v!=k:
            before=(h-u)//(v-k)
            for point in (before,before+1):
                if lo<point<=hi:
                    cuts.add(point)
    levels=sorted(cuts)
    runs=[]
    for i,j in zip(levels,levels[1:]):
        winners=sorted(group,key=lambda k:(lines[k][0]+i*lines[k][1],k))[:2]
        if not final:
            winners.sort()
        if runs and winners==runs[-1][2]:
            runs[-1][1]=j-1
        else:
            runs.append([i,j-1,winners])
    return runs


def tiles(book,a,b):
    cells=[[0,TOP,[1]]]
    for _ in range(book.h-1):
        cells=[nxt for lo,hi,parents in cells for nxt in layer(
            children(parents),a["keep"],b["keep"],book,lo,hi,False)]
    for x,y,parents in cells:
        for z,w,seq in layer(children(parents),a["finish"],b["finish"],book,0,TOP,True):
            loss=0
            for i in seq:
                if book.price(i)["loss"]<=1:
                    break
                loss+=1
            yield x,y,z,w,loss


def scan(books,a,b):
    events=defaultdict(list)
    events[0]=[]
    events[TOP+1]=[]
    cuts={0,TOP+1}
    blocks=[]
    for book in books:
        boxes=list(tiles(book,a,b))
        blocks.append(len(boxes))
        check(sum((y-x+1)*(w-z+1) for x,y,z,w,n in boxes)==(TOP+1)**2,"incomplete grid")
        for x,y,z,w,n in boxes:
            if n:
                events[x].append((z,w+1,n))
                events[y+1].append((z,w+1,-n))
                cuts.update((z,w+1))
    cut=sorted(cuts)
    index={v:i for i,v in enumerate(cut)}
    density=np.zeros(len(cut)-1,dtype=np.int64)
    lengths=np.diff(cut)
    points=sorted(events)
    best=None
    for x,y in zip(points,points[1:]):
        for l,r,out in events[x]:
            density[index[l]:index[r]]+=out
        score=int(density.min())
        if best is None or score<best["loss"]:
            best=dict(x=x,y=cut[int(density.argmin())],loss=score,count=0)
        if score==best["loss"]:
            best["count"]+=int(lengths[density==score].sum())*(y-x)
    best.update(tiles=blocks,priced=[len(t.outcomes) for t in books])
    model={key:blend(a[key],b[key],best[coord]) for key,coord in (("keep","x"),("finish","y"))}
    return model,best


def new_case(doc):
    if doc["spec"]["family"] in ("heat","aperture"):
        return Independent(field["geometry"](doc))
    return Independent(Replay(doc))


def audit(report,receipts,source,cache):
    fingerprint,evidence=source
    tag,_,mode=report["method"].partition("-")
    check(fingerprint==report["inputs"] and token(report)==receipts["output"],"input or output digest")
    check(len(report["columns"])==48 and len(set(report["columns"]))==48,"column metadata")
    names=[[k for k,r in evidence.items() if r["spec"]["family"] in group] for group in TAGS]
    if mode=="all":
        names=[sum(names,[])]
    elif mode=="reversed":
        names.reverse()
    elif mode=="last":
        names=names[-1:]
    books=[]
    data=[]
    model=INIT
    checks=[]
    for group,record,clock in zip(names,report["stages"],receipts["stages"],strict=True):
        admission=[]
        for k in group:
            if k not in cache:
                cache[k]=new_case(evidence[k])
            book=Book(cache[k],k)
            trace,pairs=walk(book,model,True)
            books.append(book)
            admission.append(trace)
            data.extend(pairs)
        check(len(books)==record["end"] and token(admission)==record["trace"],"rollout history")
        update,sizes=derive(data,tag)
        check(update==record["update"] and sizes==record["pairs"],"direction or sample count")
        if mode=="direct":
            model,cert=update,None
        else:
            model,cert=scan(books,model,update)
        check(model==record["chosen"] and cert==record["certificate"],"different optimum")
        totals=dict(prices=sum(len(b.outcomes) for b in books),
                    expansions=sum(len(b.visited) for b in books))
        check(all(record[k]==v==clock[k] for k,v in totals.items()),"consumption")
        checks.append(dict(weights=token(model),loss=cert and cert["loss"],**totals))
        print(report["method"],len(books),checks[-1]["loss"],flush=True)
    check(report["admission"]==sum(2*b.h for b in books) and report["rows"]==len(data),"rollout size")
    for b,r in zip(books,report["records"],strict=True):
        check(r==dict(key=b.key,prices=[[i,e["cost"]] for i,e in b.outcomes.items()]),"charged prices")
    return checks


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/frontier"))
    p.add_argument("--timing",type=Path,default=Path("results/frontier-time"))
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--methods",nargs="+",choices=METHODS,default=METHODS)
    a=p.parse_args()
    source=stock()
    cache={}
    verified={}
    for method in a.methods:
        name=method+".json"
        report=read(a.root/name)
        check(report["method"]==method,"swapped method")
        verified[method]=audit(report,read(a.timing/name),source,cache)
    with a.out.open("x") as f:
        json.dump(verified,f,sort_keys=True,separators=(",",":"))
        f.write("\n")
