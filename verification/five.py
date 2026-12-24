"""Verify the exact minimum extra log using only the stated labels.

The real optimum and gain are inputs. Recompute the two relevant scores
with rational arithmetic and nearest-even rounding. Seal terminal queries
after the 1,683 initial labels and exactly five additional ones.
"""
import argparse
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from math import lcm
from pathlib import Path
import json
import runpy

audit=runpy.run_path(str(Path(__file__).with_name("influence.py")))
helper=audit["helper"]
check,dot,TOP=helper["check"],helper["dot"],helper["TOP"]
DIGEST="f599ef7bd1e98d7b7bcd9627ad9638724ba714c468802f2e916bbc0dd5172b61"
EXTRA=(
    ("1-017","01000"),("missing-07-05-standard","1110"),("missing-07-05-standard","1111"),
    ("missing-20-08-unequal","0101010"),("surface-04-08-shift","0000100")
)
ALTERNATE=EXTRA[:3]+(("cycle-10-04-unequal","101"),)+EXTRA[4:]
REVIEW=(
    ("0-031","111"),("1-017","01000"),("2-004","10001"),
    ("cycle-06-05-unequal","0010"),("cycle-10-04-unequal","101")
)
REQUIRED=("1-017","01000")
TESTS=(
    (0,11542,"1-017",True,4),
    (2285,25538,"block-17-24-even",False,2),
    (10308,55878,"1-022",False,2),
    (30302,42363,"cycle-06-07-unequal",True,1),
    (46,11542,"surface-04-07-standard",True,4),
)


def unit(n,k):
    return [int(j==k) for j in range(n)]


A=dict(branch=unit(19,9),priority=unit(27,9),scale=1)
B=dict(branch=unit(19,18),priority=unit(27,5),scale=1)


def geometry(doc):
    """Check the continuous optimum without loading any integer witness."""
    spec=doc["spec"]
    if spec["family"] in ("cycle","surface"):
        system=helper["shifted"]["system"](spec)
    else:
        poly=helper["polynomial"]
        sites,goal=poly["response"](spec)
        M=[[v**j for v in sites] for j in range(len(goal))]
        system=M,goal,poly["origin"](sites,goal,1),poly["chart"](spec)
    M,y,b,H=system
    w=spec["noise"] or [1]*len(b)
    a=list(map(F,doc["row"]))
    g=list(map(F,doc["dual"]))
    check([dot(r,a) for r in M]==y and all(dot(col,g)==0 for col in H),"real constraints")
    check(all(abs(v)<=t for v,t in zip(g,w,strict=True)) and
          dot(w,map(abs,a))==F(doc["real"])==dot(g,b)>0,"duality")
    J=doc["inactive"]
    check(len(J)==len(H) and not any(a[j] for j in J),"active set")
    return helper["marginal"]["start"](doc,system)


def step(u,j,v,axis):
    z=v-u[j]
    return [a+axis[k]*z if k in axis else a for k,a in enumerate(u)]


def compare(a,b):
    l,r=round(a*10**7),round(b*10**7)
    return round(F(10**6*(l-r),500000+l+r))


class Restricted:
    def __init__(self,row):
        doc=row["geometry"]
        self.C=1<<doc["bits"]
        self.opt=F(doc["real"])*self.C
        self.budget=self.opt*F(doc["spec"]["tolerance"])
        b,H,w,M,y,_,mean,_,_,steps,_=geometry(doc)
        self.b,self.H,self.w,self.M,self.y=b,H,w,M,y
        self.steps=steps
        self.h=len(steps)-1
        self.states={():mean}
        self.features={}
        self.start={tuple(map(int,p)):v for p,v in row["observed"]}
        self.allowed=dict(self.start)
        self.sealed=False
        self.seen={}
        check(len(self.start)==len(row["observed"]) and all(type(v) is bool for v in self.start.values()),
              "invalid labels")

    def signal(self,v,den):
        return [self.C*den*a+dot(r,v) for a,r in zip(self.b,self.H)]

    def forecast(self,v):
        den=lcm(*(a.denominator for a in v))
        u=[a.numerator*(den//a.denominator) for a in v]
        # The dual linear part equals the real optimum on the whole chart.
        cost=dot(self.w,map(abs,self.signal(u,den)))
        return (F(cost,den)-self.opt)/self.budget

    def expand(self,path):
        if path not in self.features:
            if path not in self.states:
                self.expand(path[:-1])
            u=self.states[path]
            j,_,direction,*_=self.steps[len(path)]
            k,_,axis,*_=self.steps[len(path)+1]
            near=round(u[j])
            costs=[]
            distances=[]
            for c,v in enumerate((near,near+(1 if u[j]>=near else -1))):
                w=step(u,j,v,direction)
                self.states[path+(c,)]=w
                # Only three quarters of the next displacement are applied.
                t=(w[k]+3*round(w[k]))/4
                costs.append(self.forecast(step(w,k,t,axis)))
                distances.append(abs(u[j]-v))
            row=[0]*19
            row[5],row[9],row[18]=compare(*distances),compare(*costs),10**6
            self.features[path]=row
        return (self.features[path],)

    def trial(self,path):
        check(not self.sealed and path in self.allowed,"unretained label requested")
        if path not in self.seen:
            check(len(path)==self.h and set(path)<={0,1},"invalid path")
            rank=[]
            for j,c in enumerate(path):
                row=self.expand(path[:j])[0]
                rank.append([(1-2*c)*v for v in row]+[0]*8)
            coords=list(map(round,self.states[path]))
            signal=self.signal(coords,1)
            check([dot(row,signal) for row in self.M]==[self.C*v for v in self.y],"response")
            price=dot(self.w,map(abs,signal))
            ok=price<=self.opt+self.budget
            check(ok==self.allowed[path],"wrong label")
            self.seen[path]=dict(rank=None if ok else rank,coords=coords,cost=price)
        return self.seen[path]

    def candidates(self,x,y):
        """Two hypothetical paths. No final-coordinate rounding or price."""
        def walk(flip):
            p=()
            for j in range(self.h):
                f=self.expand(p)[0]
                c=(TOP-x)*f[9]+x*f[18]>0
                p+=(int(c!=(j==flip)),)
            return p
        first=walk(None)
        score=[]
        for j,c in enumerate(first):
            f=self.expand(first[:j])[0]
            score.append((1-2*c)*((TOP-y)*f[9]+y*f[5]))
        return first,walk(score.index(max(score)))


def lower(cases,table):
    """Exclude budgets <=4 for EVERY completion before querying any extension."""
    _,_,_,loss,known,sections=table
    few=(known>=len(cases)-4)
    demand=0
    burden=Counter()
    details=[]
    for x,y,excluded,heavy,multiplier in TESTS:
        base=0
        missing=0
        own=loss*0
        for region in sections[list(cases).index(excluded)]:
            own[region]+=1
        retained=loss-own
        optimistic=int(retained.min())
        at_best=len(cases)-int(known[retained==optimistic].max())
        floor=int(retained[few].min())
        coefficients=Counter()
        for k,case in cases.items():
            if k==excluded:
                continue
            p,q=case.candidates(x,y)
            if case.start.get(p) is True:
                continue
            missing+=int(p not in case.start or q not in case.start)
            if p in case.start:
                base+=1
            else:
                coefficients[k,p]+=1
            if case.start.get(q) is True:
                continue
            if p in case.start and q in case.start:
                base+=1
            elif q in case.start or (p not in case.start and heavy):
                coefficients[k,p]+=1
            else:
                coefficients[k,q]+=1
        # A nonoptimizer needs floor+1. An optimizer must settle the
        # first unknown label on every unresolved retained trajectory.
        need=min(missing,floor+1-base)
        check(need>0,"redundant cut")
        if excluded==TESTS[-1][2]:
            k,p=REQUIRED
            check(min(missing,optimistic+1-base)>0,"budget-dependent requirement")
            check(set(coefficients)=={(k,tuple(map(int,p)))},"no unique requirement")
            check(set(EXTRA)&set(REVIEW)=={REQUIRED},"too many shared records")
        demand+=need*multiplier
        burden.update({t:v*multiplier for t,v in coefficients.items()})
        details.append(dict(x=x,y=y,excluded=excluded,first=heavy,multiplier=multiplier,
                            optimistic=base,initial_min=optimistic,initial_missing=at_best,
                            floor=floor,unresolved=missing,required=need,support=len(coefficients)))
    capacity=max(burden.values())
    check((demand,capacity)==(17,4) and demand>4*capacity,"changed lower bound")
    return dict(demand=demand,capacity=capacity,minimum=5,
                forced=REQUIRED,tests=details,load_counts=sorted(Counter(burden.values()).items()))


def run(data,extra=EXTRA):
    raw=data.read_bytes()
    check(sha256(raw).hexdigest()==DIGEST,"different starting ledger")
    rows=json.loads(raw)
    cases={r["task"]:Restricted(r) for r in rows}
    check(len(cases)==len(rows)==639 and sum(len(t.start) for t in cases.values())==1683,
          "unexpected log")
    # Check the undeleted certificate using the starting labels alone.
    before=[]
    for case in cases.values():
        for path in case.start:
            case.trial(path)
        before.append(list(helper["boxes"](case,case.start,A,B)))
    table=audit["dense"](before)
    _,_,width,loss,known,_=table
    active=loss==loss.min()
    check(int(loss.min())==215 and int(width[active].sum())==23439 and
          int(known[active].min())==len(rows),"incomplete starting log")
    for case in cases.values():
        case.sealed=True
    necessary=lower(cases,table)
    check(sum(len(t.seen) for t in cases.values())==1683,"additional query")
    if extra is None:
        return dict(priced=1683,lower=necessary)
    for case in cases.values():
        case.sealed=False
    additions=[]
    for name,path in extra:
        key=tuple(map(int,path))
        t=cases[name]
        check(key not in t.allowed,"duplicate extension")
        t.allowed[key]=False
        v=t.trial(key)
        additions.append(dict(key=name,path=path,coords=v["coords"],cost=v["cost"]))
    groups=[]
    for case in cases.values():
        for path in case.allowed:
            case.trial(path)
        groups.append(list(helper["boxes"](case,case.allowed,A,B)))
        case.sealed=True
    report,shape,records=audit["correct"](groups,None)
    check(len(records)==640 and report["loss"]==215 and report["optima"]==23439,
          "changed primary result")
    check(necessary["minimum"]==len(extra),"inexact bound")
    return dict(before=1683,priced=sum(len(t.seen) for t in cases.values()),
                prefixes=sum(len(t.features) for t in cases.values()),extra=additions,
                partition=shape,summary=report,lower=necessary)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data",type=Path,default=Path("results/influence/starting.json"))
    options=p.add_mutually_exclusive_group()
    options.add_argument("--alternate",action="store_true")
    options.add_argument("--review",action="store_true")
    options.add_argument("--lower-only",action="store_true")
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    extra=ALTERNATE if args.alternate else REVIEW if args.review else EXTRA
    report=run(args.data,None if args.lower_only else extra)
    if args.out:
        with args.out.open("x") as f:
            json.dump(report,f,sort_keys=True,separators=(",",":"))
            f.write("\n")
    verdict="Lower bound" if args.lower_only else "Minimum additional observations"
    print(report["priced"],"path labels checked.",verdict,
          report["lower"]["minimum"])
