"""Verify the optimum evidence count given the convex measurement interface.

Inputs are geometry, path identifiers, a convex projection and the few
queried prices with alternative scalar curves. The original 1,272 labels,
the full table, optimizer outputs and training weights are never loaded.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from math import ceil,floor,lcm
from pathlib import Path
import json
import runpy

HERE=Path(__file__).parent
minimum=runpy.run_path(str(HERE/"minimum_log.py"))
analysis=runpy.run_path(str(HERE/"convex.py"))
f=minimum["FIVE"]
raw,check=minimum["raw"],f["check"]
sensors=analysis["SENSORS"]


def read(path):
    return json.loads(path.read_bytes())


def fractions(task,p):
    """Evaluate in the original signal coordinates, before the last rounding."""
    task.expand(p[:-1])
    state=task.states[p]
    j=task.steps[-1][0]
    check(all(v.denominator==1 for i,v in enumerate(state) if i!=j),"unfinished state")
    d=lcm(*(v.denominator for v in state))
    coords=[int(x*d) for x in state]
    origin=task.signal(coords,d)
    delta=round(state[j])*d-coords[j]
    v=[y[j]*delta for y in task.H]
    def observe(a,b):
        # A hinge formula uses the continuous magnitude, never the price
        # of an integral continuation. This includes the centered unit fold.
        total=0
        for x,y,k in zip(origin,v,task.w,strict=True):
            base=abs(200*x+(a+b)*y)
            total+=k*(base+max(0,abs((b-a)*y)-base))
        return F(total,200*d)
    return tuple(observe(a,b) for a,b in sensors),int(delta==0)


def parity(task,p):
    # Project the weights on the affine chart, then reduce a single scalar.
    w=task.w
    signed=task.C*f["dot"](w,task.b)
    for v,col in zip(task.states[p],zip(*task.H,strict=True),strict=True):
        signed+=f["dot"](w,col)*round(v)
    return signed%2


def limits(coeff,values):
    lower=[]
    upper=[]
    for row in coeff:
        v=f["dot"](row[:-1],values)
        if row[-1]>0:
            lower.append(-v/row[-1])
        elif row[-1]<0:
            upper.append(v/(-row[-1]))
        else:
            check(v>=0,"incompatible observations")
    a,b=ceil(max(lower)),floor(min(upper))
    check(a<=b,"empty price interval")
    return a,b


def conflict(doc,obs,base,cut,bit):
    atoms=doc["alternate"]
    check(atoms and all(type(x) is int and F(w)>0 for x,w in atoms),"invalid alternate")
    def price(t):
        return sum(F(w)*abs(t-x) for x,w in atoms)
    # The global minimum of a sum of positive absolute values occurs
    # at one of the knots. Verify even the original real lower bound.
    check(all(price(x)>=base for x,_ in atoms),"too small")
    check(obs==tuple((price(a)+price(b))/2 for a,b in sensors),"measurement changed")
    value=price(100)
    check(value.denominator==1 and int(value)==doc["alternative_cost"],"not an integer price")
    check((value<=cut)!=(doc["price"]<=cut),"no change in label")
    check(bit is None or int(value)%2==bit,"parity changed")


class Observed(f["Restricted"]):
    def __init__(self,geometry):
        super().__init__(dict(geometry=geometry,observed=[]))
        self.sealed=True
        self.charge=0

    def infer(self,p,ok):
        check(p not in self.start and type(ok) is bool,"invalid observation")
        self.start[p]=ok
        # The section under study uses only the first 19 components
        # of the repair priority. The remaining eight are always ignored.
        ranks=[[(1-2*c)*u for u in self.expand(p[:i])[0]]+[0]*8 for i,c in enumerate(p)]
        self.seen[p]=dict(rank=None if ok else ranks)

    def disclose(self,p,price):
        check(type(price) is int and p not in self.start,"invalid price")
        self.allowed[p]=price<=self.opt+self.budget
        self.sealed=False
        v=super().trial(p)
        self.sealed=True
        check(v["cost"]==price,"incorrect disclosure")
        self.charge+=1
        self.start[p]=self.allowed[p]

    def trial(self,p):
        check(p in self.start,"unmeasured input")
        return self.seen[p]


def find_winner(cases,values,growth,key,path):
    for x,y,_ in growth:
        first,second=cases[key].candidates(x,y)
        reaches=first==path or (not cases[key].start[first] and second==path)
        if not reaches:
            continue
        losses={}
        for j,t in cases.items():
            p,q=t.candidates(x,y)
            losses[j]=0 if t.start[p] else 1 if t.start[q] else 2
        cost=sum(losses.values())
        for omitted in values:
            if cost-losses.get(omitted,0)==values[omitted][0]:
                return dict(x=x,y=y,omitted=omitted)
    raise ValueError("missing winning trajectory")


def verify(root,program,use_parity):
    compilation=read(program)
    sharp=analysis["check_program"](compilation)
    rows=[r["coefficients"] for r in compilation["relations"]]
    inputs=read(root/"batch.json")
    data=read(root/("parity.json" if use_parity else "proof.json"))
    geo=[[r["task"],r["geometry"]] for r in inputs]
    check(sha256(raw(geo)).hexdigest()==minimum["GEOMETRY"],"source identity")
    disputed={(d["task"],d["path"]):d for d in data["direct"]}
    check(len(disputed)==len(data["direct"]),"duplicate price")
    cases={}
    groups=[]
    totals=Counter()
    obtained=[]
    direct=[]
    for row in inputs:
        check(set(row)=={"task","geometry","paths"},"unexpected source field")
        key=row["task"]
        t=Observed(row["geometry"])
        cases[key]=t
        cut=t.opt+t.budget
        for code in row["paths"]:
            p=tuple(map(int,code))
            check(len(p)==t.h and set(p)<={0,1},"bad path")
            v,aligned=fractions(t,p)
            low,high=limits(rows,v)
            bit=None
            totals["already_integral"]+=aligned
            totals["vectors"]+=1
            totals["single_price"]+=int(low==high)
            if low<=cut<high and use_parity:
                totals["parity_probes"]+=1
                bit=parity(t,p)
                low+=(bit-low)%2
                high-=(high-bit)%2
                check(low<=high,"contradictory parity")
            if high<=cut or low>cut:
                t.infer(p,high<=cut)
                totals["inferred_success" if high<=cut else "inferred_failure"]+=1
            else:
                d=disputed.get((key,code))
                check(d is not None,"missing price")
                check(d["range"]==list(limits(rows,v)) and low<=d["price"]<=high,"wrong bounds")
                if use_parity:
                    check(bit==d["parity"]==d["price"]%2,"wrong parity")
                t.disclose(p,d["price"])
                conflict(d,v,t.opt,cut,bit)
                direct.append((key,p))
            obtained.append([key,code,t.start[p]])
        groups.append(list(f["helper"]["boxes"](t,t.start,f["A"],f["B"])))
    check(len(direct)==len(disputed)==sum(c.charge for c in cases.values()),"price count")
    check(totals["vectors"]==data["measurements"] and len(obtained)==totals["vectors"],"vector count")
    digest=sha256(json.dumps(obtained,separators=(",",":")).encode()).hexdigest()
    report,required,opt,_=minimum["certify"](cases,groups)
    witnesses=[]
    for key,p in direct:
        check(p in required[key],"queried observation not required by an optimum")
        witness=find_winner(cases,opt,report["newly_required"],key,p)
        witnesses.append(dict(task=key,path="".join(map(str,p)),**witness))
    return dict(total=totals,minimum=len(direct),witnesses=witnesses,geometry=sharp,
                prefixes=sum(len(c.features) for c in cases.values()),fits=report["fits"],
                full=report["full"],observed_digest=digest,winning_pairs=report["winning_pairs"],digest=report["fit_digest"])


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/measurement-model"))
    p.add_argument("--program",type=Path,default=Path("results/screen/program.json"))
    p.add_argument("--parity",action="store_true")
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    result=verify(args.root,args.program,args.parity)
    print(raw(result).decode().strip())
    if args.out:
        with args.out.open("xb") as fp:
            fp.write(raw(result))
