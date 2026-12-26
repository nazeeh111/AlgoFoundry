"""Audit deployed read orders and every rational measurement in isolation.

No learned program, compiler or scoring implementation is imported.
Rebuild the physical experiment and exact budget. Visit each integral
continuation. Prove optimal fixed order by suffix DP and count the
block sign assignments by coefficient addition.
"""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256
from math import comb,gcd,isfinite
from pathlib import Path
import runpy

HERE=Path(__file__).parent
order=runpy.run_path(str(HERE/"query_order.py"))
control=runpy.run_path(str(HERE/"field_panel.py"))
v=order["v"]
check,read,raw,Q,D=(order[x] for x in ("check","read","raw","Q","D"))
SEED="a9835f1b69acbc6c37a9531bc0c77f8c52b756a2"
PRIMARY="stage-5"
dot=control["dot"]
FORMS=tuple(v["rules"](read(Path("results/screen/program.json"))))
SUPPORT=tuple(frozenset(j for j,a in enumerate(r[:-1]) if a) for r in FORMS)
WEIGHTS=tuple(tuple((j,r[j]) for j in sorted(s)) for s,r in zip(SUPPORT,FORMS))
ALL=frozenset(range(D))


def optimal(records):
    solved=order["solved"](records)
    @lru_cache(maxsize=None)
    def suffix(available):
        if not available:
            return 0,()
        count=len(records)-solved[ALL-available].bit_count()
        prior,tail=min((z,(j,)+p) for j in available for z,p in (suffix(available-{j}),))
        return prior+count,tail
    charge,indices=suffix(ALL)
    lower=sum(min(map(len,hit),default=D) for _,hit in records)
    return dict(oracle=dict(total=charge,order=list(indices)),lower=dict(total=lower))


def observed(case):
    """The last conditional mean is the only possible fractional coordinate."""
    base,H,w,M,target,_,initial,_,_,steps,_=case.world
    coords=[None]*len(steps)
    sites=sorted({z for pair in v["S"] for z in pair})
    def walk(depth,mean):
        j,ids,lift,*_=steps[depth]
        m=mean[j]
        nearest=round(m)
        if depth<case.h:
            for val in (nearest,nearest+(1 if m>=nearest else -1)):
                coords[j]=val
                child={k:mean[k]+lift[k]*(val-m) for k in ids}
                yield from walk(depth+1,child)
            return
        coords[j]=nearest
        num=[dot(row,coords)+case.C*c for row,c in zip(H,base,strict=True)]
        check([dot(row,num) for row in M]==[x*case.C for x in target],"incorrect recovery")
        price=dot(w,map(abs,num))
        check(price>=case.ref,"price below real optimum")
        # Evaluate at the *integer* endpoint plus t-1 times the last
        # signed innovation. No use of the producer's symmetric folds.
        d=m.denominator
        step=nearest*d-m.numerator
        data=[(100*d*y,h[j]*step,k) for y,h,k in zip(num,H,w,strict=True)]
        values={x:sum(k*abs(a+(x-100)*b) for a,b,k in data) for x in sites}
        check(values[100]==price*100*d,"price endpoint")
        measurements=[F(values[a]+values[b],200*d) for a,b in v["S"]]
        yield price,[(q-(measurements[0] if 4<=i<10 else case.ref))/case.budget
                     for i,q in enumerate(measurements)]
    yield from walk(0,initial)


def compiled(ref,budget):
    k=(ref+budget).__floor__()
    # For a strict integer inequality multiply out the positive denominator.
    answer=[]
    for f,w in zip(FORMS,WEIGHTS,strict=True):
        b=f[-1]*Q*(k+int(f[-1]<0)-ref)/budget
        answer.append((sum(abs(a) for j,a in w)*v["ERROR"]+b.__floor__()))
    return answer


def classify(x,edges):
    hits=[]
    correct=set()
    for i,w in enumerate(WEIGHTS):
        if sum(a*x[j] for j,a in w)+edges[i]<0:
            hits.append(i)
            correct.add(FORMS[i][-1]<0)
    check(len(correct)<=1,"conflicting proofs")
    return hits,next(iter(correct),None)


@lru_cache(maxsize=None)
def discovery(seq):
    """Timestamp the last term of each proof and independently rank checks."""
    times={i:j for j,i in enumerate(seq,1)}
    check(set(times)==ALL and len(seq)==D,"program repeats a read")
    exposed=[max(times[i] for i in s) for s in SUPPORT]
    ranks=sorted(range(len(exposed)),key=exposed.__getitem__)
    return [(a,ranks.index(i)+1) for i,a in enumerate(exposed)]


def verify_case(case,w,doc):
    n=1<<case.h
    check(n==doc["paths"]==len(doc["stored"]),"candidate count")
    edge=compiled(case.ref,case.budget)
    integer=Q*((case.ref+case.budget).__floor__()+F(1,2)-case.ref)/case.budget
    actors=dict(w,integer=dict(w["analytic"],cut=integer.__floor__()))
    counts={k:Counter() for k in actors}
    checks=Counter()
    direct=[]
    catalog=[]
    answers=[]
    peak=F(0)
    good=0
    for i,(x,(price,q)) in enumerate(zip(doc["stored"],observed(case),strict=True)):
        check(len(x)==D and all(type(t) is int for t in x),"invalid vector")
        error=max(abs(t-Q*z) for t,z in zip(x,q,strict=True))
        check(error<=v["ERROR"],"calibration failure "+doc["key"]+"/"+str(i))
        peak=max(peak,error)
        hits,decision=classify(x,edge)
        catalog.append((x,set(SUPPORT[j] for j in hits)))
        good+=int(price<=case.ref+case.budget)
        if decision is None:
            direct.append([i,price])
            answers.append("?")
        else:
            check(decision==(price<=case.ref+case.budget),"incorrect measurement proof")
            answers.append(str(int(decision)))
        for name,r in actors.items():
            seq=tuple(r["prefix"])
            if r["test"] is not None:
                check(r["test"] in seq,"unpaid measurement")
                seq+=tuple(r["low"] if x[r["test"]]<=r["cut"] else r["high"])
            positions=discovery(seq)
            depth,cost=min((positions[p] for p in hits),default=(D,len(FORMS)))
            counts[name][depth]+=1
            checks[name]+=cost
    check(direct==doc["direct"] and "".join(answers)==doc["verdict"],"price query or reply mismatch")
    summary={k:dict(hist=[list(p) for p in sorted(m.items())],total=sum(i*j for i,j in m.items()),
                    checks=checks[k]) for k,m in counts.items()}
    summary.update(optimal(catalog))
    check(summary==doc["actors"],"different read cost or oracle")
    for k,a in summary.items():
        if k.endswith("-static") or k=="listed":
            check(a["total"]>=summary["oracle"]["total"],"fixed order lower bound")
        check(a["total"]>=summary["lower"]["total"],"proof lower bound")
    return peak,good


def tail(values):
    """Exact signs via ordinary binomial polynomial products, truncated at the tail."""
    values=[t for t in values if t]
    if not values:
        return F(1)
    d=gcd(*values)
    trials=Counter(abs(k)//d for k in values)
    cost=sum(-k//d for k in values if k<0)
    other=sum(k//d for k in values if k>0)
    reflected=other<cost
    limit=other-1 if reflected else cost
    poly={0:1} if limit>=0 else {}
    for step,n in sorted(trials.items(),reverse=True):
        if step>limit:
            continue
        out=defaultdict(int,poly)
        for j in range(1,min(n,limit//step)+1):
            coeff=comb(n,j)
            add=j*step
            for k,v0 in poly.items():
                if k+add<=limit:
                    out[k+add]+=coeff*v0
        poly=out
    p=F(sum(poly.values()),1<<len(values))
    return 1-p if reflected else p


def contrasts(data):
    names=sorted(data[0]["actors"])
    actual={}
    for label in ("all","heat","aperture","heat-shift","aperture-shift"):
        subset=[x for x in data if label=="all" or
                x["key"].split("-")[0]==label.split("-")[0] and
                (not label.endswith("-shift") or x["key"].endswith("-shift"))]
        totals={k:sum(x["actors"][k]["total"] for x in subset) for k in names}
        weighted={k:[x["actors"][k]["total"]*256//x["paths"] for x in subset] for k in names}
        pairs={}
        for k,g in weighted.items():
            if k==PRIMARY:
                continue
            values=[y-z for y,z in zip(g,weighted[PRIMARY],strict=True)]
            groups=Counter()
            for x,delta in zip(subset,values,strict=True):
                groups[tuple(x["key"].split("-")[:-1])]+=delta
            p=tail(groups.values())
            pairs[k]=dict(savings=sum(values),wins=sum(z>0 for z in values),ties=values.count(0),
                losses=sum(z<0 for z in values),blocks=len(groups),p=str(p),
                positive=sum(t>0 for t in groups.values()),negative=sum(t<0 for t in groups.values()),
                passes=sum(values)>0 and p<F(1,20))
        actual[label]=dict(cases=len(subset),paths=sum(x["paths"] for x in subset),
            requested=sum(len(x["direct"]) for x in subset),raw=totals,
            scaled={k:sum(a) for k,a in weighted.items()},
            proof_checks={k:sum(x["actors"][k]["checks"] for x in subset)
                          for k in names if k not in {"lower","oracle"}},comparisons=pairs)
    required={"stage-5-static","balanced-static"}
    contrasts={"adaptive":set(),"oracle":{"oracle"},"cumulative":{"stage-1","stage-3"},
               "specific":{"reset","balanced","analytic"},"shift":{"analytic"}}
    tests={}
    for t,extra in contrasts.items():
        groups=("heat-shift","aperture-shift") if t=="shift" else ("heat","aperture")
        tests[t]=all(actual[s]["comparisons"][k]["passes"] for s in groups for k in required|extra)
    return dict(groups=actual,criteria=tests)


def run(fields,logs,fixture,timing=None):
    seed="fixtures" if fixture else SEED
    phases=read(fields/"run.json")
    keys=list(control["keys"](fixture))
    check(phases["keys"]==keys and phases["seed"]==seed and phases["fixtures"]==fixture,"panel ID")
    if not fixture:
        audit=read(fields/"audit.json")
        check(audit["cases"]==432 and audit["controllers"]==41 and
              len(read(fields/"summary.json")["subsets"]["all"]["arms"])==41,"open panel")
    check({p.stem for p in logs.glob("*.json")}==set(keys)|{"summary"},"mixed logs")
    fits={name:read(Path("results/read-order")/(name+".json")) for name in order["NAMES"]}
    actors=order["actors"](fits)
    check(actors[PRIMARY]==read(Path("model/read-order.json")),"incorrect deployed weights")
    rows=[]
    largest=F(0)
    successes=0
    elapsed=Counter()
    def time(k,r):
        check(set(r)=={"cpu","wall"} and all(isfinite(t) and t>=0 for t in r.values()),"bad clock")
        for unit,t in r.items():
            elapsed[k+"/"+unit]+=t
    for index,key in enumerate(keys,1):
        file=logs/(key+".json")
        doc=read(file)
        row=read(fields/"cases"/file.name)
        expected=control["phys"]["regenerate"](seed,key,fixture)
        check(key==doc["key"]==row["key"] and row["spec"]==expected,"case specification")
        case=control["geometry"](dict(row["reference"],spec=expected))
        peak,valid=verify_case(case,actors,doc)
        largest=max(largest,peak)
        successes+=valid
        rows.append({n:doc[n] for n in ("key","paths","actors","direct")})
        if timing:
            costs=read(timing/file.name)
            check(costs.pop("digest")==sha256(file.read_bytes()).hexdigest(),"stale time record")
            parts=costs.pop("programs")
            check(set(parts)==set(actors)|{"integer"},"program clocks")
            for k,t in {**parts,**costs}.items():
                time(k,t)
        if index%24==0:
            print(index,"physical stores verified",flush=True)
    audit=contrasts(rows)
    check(audit==read(logs/"summary.json"),"paired summaries")
    counts=audit["groups"]["all"]
    check(counts["paths"]==(72 if fixture else 36288),"grammar count")
    return dict(cases=len(keys),paths=counts["paths"],passing_candidates=successes,
                direct=counts["requested"],measurements=counts["paths"]*D,
                largest_tick_error=str(largest),criteria=audit["criteria"],cost=dict(elapsed))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--fields",type=Path,default=Path("results/fields"))
    p.add_argument("--logs",type=Path,default=Path("results/read-transfer"))
    p.add_argument("--fixture",action="store_true")
    p.add_argument("--timing",type=Path)
    p.add_argument("--out",required=True,type=Path)
    args=p.parse_args()
    result=run(args.fields,args.logs,args.fixture,args.timing)
    print(result["measurements"],result["criteria"],flush=True)
    with args.out.open("xb") as f:
        f.write(raw(result))
