"""Independent sparse-bound and program checker.

Enumerate tight hinges, check every rounded observation against the
rational geometry and minimize read cost by bitset intersections.
No import of the proposer, bound compiler or learning code.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from itertools import combinations,permutations
from math import gcd
from pathlib import Path
import json
import runpy

m=runpy.run_path(str(Path(__file__).with_name("measurement_model.py")))
check,raw,read=(m[k] for k in ("check","raw","read"))
COUNT=12
Q=10**7
ERROR=10
S=m["sensors"]


def test_vectors():
    # Double the averages on the raw, translated coordinates so every
    # entry is an integer. Absolute value bends plus affine functions
    # span the same convex cone as the one-sided hinges.
    def apply(f):
        return tuple(f(a)+f(b)-(2*f(0) if 4<=j<10 else 0)
                     for j,(a,b) in enumerate(S))+(2*f(100),)
    sites=sorted({v for pair in S for v in pair})
    return (apply(lambda t:1),apply(lambda t:t),
            *(apply(lambda t:abs(t-z)) for z in sites[1:-1]))


def det(rows):
    if len(rows)==2:
        (a,b),(c,d)=rows
        return a*d-b*c
    (a,b,c),(d,e,f),(g,h,i)=rows
    return a*(e*i-f*h)+b*(f*g-d*i)+c*(d*h-e*g)


def sparse():
    vectors=test_vectors()
    found=set()
    for n in (2,3):
        for cols in combinations(range(COUNT),n):
            for which in ([None] if n==2 else range(2,len(vectors))):
                indices=(*cols,COUNT)
                system=(*vectors[:2],) if n==2 else (*vectors[:2],vectors[which])
                normal=[0]*(COUNT+1)
                for j,k in enumerate(indices):
                    minor=[[r[c] for c in indices if c!=k] for r in system]
                    normal[k]=(-1)**j*det(minor)
                if not normal[-1]:
                    continue
                g=gcd(*normal)
                values=[sum(normal[i]*r[i] for i in indices) for r in vectors]
                check(values[:2]==[0,0],"affine test")
                if max(values)>0 and min(values)<0:
                    continue
                check(min(values)<0 or max(values)>0,"ambiguous orientation")
                s=-1 if min(values)<0 else 1
                found.add(tuple(s*z//g for z in normal))
    return found


def rules(program):
    m["analysis"]["check_program"](program)
    tests=sparse()
    check(len(tests)==92 and sum(sum(x!=0 for x in r)==3 for r in tests)==10,
          "different sparse catalog")
    for item in program["relations"]:
        a=item["coefficients"]
        if a[-1]:
            tests.add((a[0]+sum(a[4:10]),*a[1:]))
    def mask(t):
        return sum(1<<i for i,v in enumerate(t[:-1]) if v)
    return sorted(tests,key=lambda r:(mask(r).bit_count(),mask(r),r))


def intervals(case,path,x):
    actual,_=m["fractions"](case,path)
    exact=[(v-(actual[0] if 4<=i<10 else case.opt))/case.budget for i,v in enumerate(actual)]
    deviation=max(abs(Q*v-z) for v,z in zip(exact,x,strict=True))
    check(deviation<=ERROR,"stored reading outside certified band")
    return deviation


def classify(rows,x,case):
    threshold=(case.opt+case.budget).__floor__()
    hit=set()
    verdict=set()
    for r in rows:
        t=r[-1]
        v=sum(a*b+abs(a)*ERROR for a,b in zip(r[:-1],x,strict=True))
        if v*case.budget+t*Q*(threshold+int(t<0)-case.opt)<0:
            verdict.add(t<0)
            hit.add(frozenset(i for i,c in enumerate(r[:-1]) if c))
    check(len(verdict)<=1,"contradictory signs")
    return hit


def best_program(records):
    """Recover the ordering and threshold including all integer ties.

    A pair solves save ten readings and a triple solves save nine, so
    a plan maximizes 9 * triple coverage + pair coverage. For each
    first reading, discard suffixes with an earlier dominating suffix.
    """
    n=len(records)
    solved=Counter()
    for j,(x,hit) in enumerate(records):
        for pattern in hit:
            if len(pattern)<=3:
                solved[pattern]|=1<<j
                if len(pattern)==2:
                    for i in range(COUNT):
                        solved[pattern|{i}]|=1<<j
    best=None
    fixed=None
    history=[]
    for i in range(COUNT):
        rest=[t for t in range(COUNT) if t!=i]
        options=[]
        for j,k in permutations(rest,2):
            a=solved[frozenset([i,j])]
            b=solved[frozenset([i,j,k])]
            if not any(a&u==a and b&v==b for u,v,_ in options):
                options.append((a,b,(j,k)))
        def suffix(group):
            return min((12*group.bit_count()-(a&group).bit_count()-9*(b&group).bit_count(),order)
                       for a,b,order in options)
        all_bits=(1<<n)-1
        a,z=suffix(all_bits)
        fixed=min(fixed or (a,i,z),(a,i,z))
        centers=Counter()
        for j,(x,_) in enumerate(records):
            centers[x[i]]|=1<<j
        levels=sorted(centers)
        left=0
        cost=None
        for u,v in zip(levels,levels[1:]):
            left|=centers[u]
            l,h=suffix(left)
            r,t=suffix(all_bits^left)
            trial=(l+r,i,(u+v)//2,h,t)
            if best is None or trial<best:
                best=trial
            cost=min(cost,l+r) if cost is not None else l+r
        history.append([i,a,len(levels)-1,cost])
    def policy(i,c,x,y):
        return dict(first=i,cut=c,low=list(x),high=list(y))
    g,i,z=fixed
    straight=policy(i,0,z,z)
    if best is None or best[0]>=g:
        chosen,cost=straight,g
    else:
        chosen,cost=policy(*best[1:]),best[0]
    return dict(examples=n,static=straight,adaptive=chosen,read_counts=[g,cost],by_first=history)


def profile(models,records):
    reports={}
    for name,actor in models.items():
        bins=Counter()
        for x,hits in records:
            i=actor["first"]
            k,v=actor["low"] if x[i]<=actor["cut"] else actor["high"]
            if frozenset((i,k)) in hits:
                bins[2]+=1
            elif any(r<={i,k,v} for r in hits):
                bins[3]+=1
            else:
                bins[12]+=1
        reports[name]=[bins[2],bins[3],bins[12],sum(t*m for t,m in bins.items())]
    reports.update(resolved_by_any_pair=sum(any(len(t)==2 for t in s) for x,s in records),
                   resolved_by_any_triple=sum(any(len(t)<=3 for t in s) for x,s in records),
                   direct=sum(not hits for x,hits in records))
    return reports


def verify(root,training):
    forms=rules(read(root/"screen/program.json"))
    check(read(training/"inequalities.json")==dict(scale=Q,error=ERROR,
        coefficients=list(map(list,forms))),"coefficient archive")
    measurements=read(training/"observations.json")
    ref=read(root/"measurement-model/batch.json")
    check(sha256(raw([[r["task"],r["geometry"]] for r in ref])).hexdigest()==
          m["minimum"]["GEOMETRY"],"measurement geometry")
    tasks={r["task"]:m["Observed"](r["geometry"]) for r in ref}
    bank={}
    largest=F(0)
    for k,code,x in measurements:
        check(len(x)==COUNT and all(type(v) is int for v in x) and (k,code) not in bank,"sensor array")
        case=tasks[k]
        p=tuple(map(int,code))
        deviation=intervals(case,p,x)
        largest=max(deviation,largest)
        bank[k,code]=x,classify(forms,x,case)
        if len(bank)%1000==0:
            print("Verified",len(bank),"stored vectors",flush=True)
    stages=read(root/"unpriced-sequence.json")
    other=read(root/"unpriced/balanced.json")["inputs"]
    check(len(stages)==5 and len(other)==sum(map(len,stages))==2160,"training schedules")
    check({tuple(v) for stage in [*stages,other] for v in stage}==set(bank),"missing vector")
    actors={"fixed":dict(first=2,cut=Q,low=[11,3],high=[3,11])}
    hist=[]
    for j,group in enumerate([*stages,other],1):
        if j==6:
            original=hist
            hist=[]
        hist.extend(bank[k,p] for k,p in group)
        model=best_program(hist)
        key="balanced" if j==6 else f"stage-{j}"
        check(model==read(training/(key+".json")),"suboptimal program "+key)
        actors[key]=model["adaptive"]
        actors[key+"-static"]=model["static"]
        print(key,"optimal cost",model["read_counts"],flush=True)
    result=dict(original=profile(actors,original),balanced=profile(actors,hist))
    check(result==read(training/"scores.json"),"cross-evaluation mismatch")
    check(not any(t.charge for t in tasks.values()),"unexpected disclosure")
    return dict(cases=len(tasks),vectors=len(bank),sparse=92,forms=len(forms),price_calls=0,
                largest_tick_error=str(largest),optimal_fits=12,profiles=result)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results"))
    p.add_argument("--training",type=Path,default=Path("results/read-store"))
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    report=verify(args.root,args.training)
    print("Admissible readings",report["vectors"],float(F(report["largest_tick_error"])),flush=True)
    with args.out.open("xb") as out:
        out.write(raw(report))
