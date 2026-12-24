"""Independent audit of the logged filter observations and exact policy refits.

This reader has no project designer imports. It builds the averages, real
response directions and tested numerators from the proof files. It uses
a direct quadratic cross-check of observed paths within each task and
a vector of elementary intervals to certify the optimizers.
"""
import argparse
from collections import defaultdict
from fractions import Fraction as F
from hashlib import sha256
import json
from math import gcd
from pathlib import Path
import runpy
import numpy as np

HERE = Path(__file__).parent
polynomial = runpy.run_path(str(HERE/"round_proof.py"))
marginal = runpy.run_path(str(HERE/"marginal_panel.py"))
shifted = marginal["signals"]
check,read,dot = (marginal[k] for k in ("check","read","dot"))
TOP = 65535
GROUPS = (("derivative",), ("block","forecast"), ("change","missing"), ("cycle",), ("surface",))


def task_proof(doc):
    spec = doc["spec"]
    if spec["family"] in ("cycle","surface"):
        n = shifted["verify"](doc)
        return n,marginal["start"](doc)
    n = polynomial["verify"](doc)
    sites,target = polynomial["response"](spec)
    origin = polynomial["origin"](sites,target,1)
    basis = polynomial["chart"](spec)
    tests = [[v**j for v in sites] for j in range(len(target))]
    check(doc["inactive"]==[i for i,r in enumerate(doc["row"]) if F(r)==0],"inactive positions")
    return n,marginal["start"](doc,(tests,target,origin,basis))


def forecast(k,m,readings,tilt,steps,axes):
    (_,raw,_), children = marginal["observe"](k,steps,m,readings,tilt,axes)
    rest = steps[k+1:]
    prices = []
    for j,(_,child,state) in enumerate(children):
        projections = []
        for t,item in enumerate(rest):
            v = child[item[0]]
            projections.append(float(round(v)-v)*axes[k+1+t])
        p = np.stack(projections)
        first = p[0]
        average = np.sum(p/np.arange(1,len(p)+1)[:,None],axis=0)
        all_rows = np.sum(p,axis=0)
        fluctuation = np.sqrt(np.sum(p**2,axis=0))
        extra = []
        for direction,amount,bound in ((first,.75,0),(first,.5,0),(first,.75,fluctuation),
                   (first,.75,abs(first)),(all_rows,.25,abs(first)),(average,.75,0),
                   (average,.75,abs(first)),(average,.75,fluctuation),(all_rows,-.5,0)):
            z = state+amount*direction
            row = np.maximum(np.abs(z),.66*bound)-z*tilt
            extra.append(float(np.round(row.sum(),7)))
        # Primitive price columns on these nine schedules, read independently.
        b = raw[j]
        prices.append([b[0],b[1],b[0]+b[12],b[0]+b[5],b[0]+b[19],b[23],b[24],b[26],b[27],*extra])
    a,b = prices
    features = tuple(round(1e6*(x-y)/(.05+x+y)) for x,y in zip(a,b))+(1000000,)
    return features, children, raw, prices


class Replay:
    def __init__(self,doc,world=None):
        if world is None:
            self.lower,world = task_proof(doc)
        else:
            self.lower=0
        self.world = world
        self.doc = doc
        self.h = doc["spec"]["size"]-1
        self.C = 1<<doc["bits"]
        self.ref = F(doc["real"])*self.C
        self.budget = self.ref*F(doc["spec"]["tolerance"])
        self.prefixes = {}
        self.outcomes = {}
        self.state = {():world[6:8]}

    def expand(self,path):
        if path not in self.prefixes:
            if path not in self.state:
                self.expand(path[:-1])
            mean,y = self.state[path]
            tilt,steps,columns = self.world[8:]
            signals,pairs,raw,prices = forecast(len(path),mean,y,tilt,steps,columns)
            for j,(_,remaining,signals1) in enumerate(pairs):
                self.state[path+(j,)] = (remaining,signals1)
            self.prefixes[path] = signals,tuple(x[0] for x in pairs),raw,prices
        return self.prefixes[path]

    def trial(self,path):
        if path not in self.outcomes:
            check(len(path)==self.h and set(path)<={0,1}, "invalid leaf")
            base,H,w,M,target,_,_,_,g,steps,axes = self.world
            coords = [None]*len(steps)
            movement = []
            signed = []
            for j,c in enumerate(path):
                features,options,_,_ = self.expand(path[:j])
                coords[steps[j][0]] = options[c]
                movement.append((options[1-c]-options[c])*axes[j])
                signed.append([int((1-2*c)*x) for x in features])
            mean,_ = self.state[path]
            final = steps[-1][0]
            coords[final] = round(mean[final])
            numerator = [dot(h,coords)+self.C*b for b,h in zip(base,H)]
            check([dot(t,numerator) for t in M]==[v*self.C for v in target],"wrong response")
            cost = dot(w,map(abs,numerator))
            excess = (cost-self.ref)/self.budget
            check(excess>=0,"real bound")
            if excess<=1:
                rank = None
            else:
                y = np.array([float(q*a/self.budget) for a,q in zip(numerator,w)])
                for j,step in enumerate(movement):
                    slope = np.sum(step*(np.sign(y)-g))
                    norm = np.abs(step).sum()
                    v = y+step/2
                    gain = float(excess)-np.sum(abs(v)-v*g)
                    q = self.h-j
                    signals = [j/7,q/7,1/q,path[j],gain/(abs(gain)+.1),-slope/norm,
                               -slope/(abs(slope)+1),gain/norm]
                    signed[j].extend(round(x*1.e6) for x in signals)
                rank = tuple(map(tuple,signed))
            self.outcomes[path] = dict(coords=coords,cost=cost,rank=rank,loss=excess,row=numerator)
        return self.outcomes[path]

    def run(self,policy):
        def follow(override):
            p = ()
            for j in range(self.h):
                v = dot(self.expand(p)[0],policy["branch"])
                p += (int((v>0)!=(j==override)),)
            return p
        first = follow(None)
        rank = self.trial(first)["rank"]
        if rank is None:
            return (first,)
        z = [dot(y,policy["priority"]) for y in rank]
        second = follow(z.index(max(z)))
        return first,second


def intersect(current,a,b,strict):
    """Intersect integer half-lines using exact fractional thresholds."""
    low,high = current
    rhs = int(strict)-TOP*a
    if a==b:
        return current if rhs<=0 else (1,0)
    edge = F(rhs,b-a)
    if a<b:
        return max(low,edge.__ceil__()),high
    return low,min(high,edge.__floor__())


def boxes(case,seen,a,b):
    def ends(row,k):
        return dot(row,a[k])*b["scale"],dot(row,b[k])*a["scale"]
    def interval(p,flip=None):
        r = (0,TOP)
        for k,c in enumerate(p):
            u,v = ends(case.expand(p[:k])[0],"branch")
            if bool(c)!=(k==flip):
                r = intersect(r,u,v,True)
            else:
                r = intersect(r,-u,-v,False)
            if r[1]<r[0]:
                break
        return r
    for p in seen:
        l,r = interval(p)
        if l>r:
            continue
        ranks = case.trial(p)["rank"]
        yield (l,r,0,TOP,int(ranks is not None),int(ranks is None))
        if ranks is None:
            continue
        priorities = [ends(row,"priority") for row in ranks]
        for q in seen:
            if q==p:
                continue
            j = next(k for k in range(len(q)) if p[k]!=q[k])
            x,y = interval(q,j)
            if max(x,l)>min(y,r):
                continue
            lo,hi = 0,TOP
            for k,(u,v) in enumerate(priorities):
                lo,hi = intersect((lo,hi),priorities[j][0]-u,priorities[j][1]-v,k<j)
            if lo<=hi:
                yield (max(x,l),min(y,r),lo,hi,int(case.trial(q)["rank"] is not None),1)


def scan(rows,top=TOP):
    """Directly update vectors over the second axis for each change of the first."""
    events = defaultdict(list)
    cuts = {0,top+1}
    for x,z,l,r,c,d in rows:
        events[x].append((l,r+1,c,d))
        events[z+1].append((l,r+1,-c,-d))
        cuts.update((l,r+1))
    levels = sorted(cuts)
    where = {q:i for i,q in enumerate(levels)}
    length = np.diff(levels)
    xs = sorted({0,top+1}|events.keys())
    v = np.zeros(len(length),np.int64)
    resolved = np.zeros_like(v)
    opt = None
    for x,z in zip(xs,xs[1:]):
        for l,r,c,d in events[x]:
            v[where[l]:where[r]] += c
            resolved[where[l]:where[r]] += d
        best = int(min(v)) if len(v)<10 else int(v.min())
        if opt and best>opt["loss"]:
            continue
        active = np.flatnonzero(v==best)
        tally = resolved[active]
        lo,hi = int(tally.min()),int(tally.max())
        idx = active[tally.argmin()]
        size = int(length[active].sum())*(z-x)
        mass = int(tally@length[active])*(z-x)
        if not opt or best<opt["loss"]:
            opt = dict(x=x,y=levels[idx],loss=best,count=size,total=mass,least=lo,most=hi)
        else:
            opt["count"] += size
            opt["total"] += mass
            opt["most"] = max(opt["most"],hi)
            if lo<opt["least"]:
                opt.update(x=x,y=levels[idx],least=lo)
    return opt


def weight_step(a,b,x,y):
    combined = {}
    for key,t in (("branch",x),("priority",y)):
        combined[key] = [(TOP-t)*u*b["scale"]+t*v*a["scale"]
                         for u,v in zip(a[key],b[key],strict=True)]
    combined["scale"] = TOP*a["scale"]*b["scale"]
    d = gcd(combined["scale"],*combined["branch"],*combined["priority"])
    return {k:[q//d for q in val] if isinstance(val,list) else val//d for k,val in combined.items()}


def derive(cases,books):
    """Refit the continuous-feedback directions using first disagreement classes."""
    branch,repair = [],[]
    for key, observed in books.items():
        case = cases[key]
        data = {p:case.trial(p) for p in sorted(observed)}
        scores = {p:float(o["loss"]/(1+o["loss"])) for p,o in data.items()}
        children = {}
        for p,price in scores.items():
            for j in range(len(p)):
                children[p[:j+1]] = min(price,children.get(p[:j+1],1.))
        for prefix in sorted({t[:-1] for t in children}):
            a,b = (children.get(prefix+(z,)) for z in (0,1))
            if a is not None and b is not None and a!=b:
                branch.append((case.expand(prefix)[0],a-b))
        for path,o in data.items():
            if o["rank"] is None:
                continue
            alternatives = {}
            for other,price in scores.items():
                if other==path:
                    continue
                j = next(j for j,a in enumerate(path) if a!=other[j])
                alternatives[j] = min(price,alternatives.get(j,1.))
            for j,x in alternatives.items():
                for i,y in alternatives.items():
                    if j>i and x!=y:
                        delta = np.subtract(o["rank"][j],o["rank"][i])
                        repair.append((delta,(y-x)/(len(alternatives)-1)))
    def fit(samples,dim):
        if not samples:
            return [0]*dim
        rows,costs = zip(*samples)
        x = np.array(rows,dtype=float)*1e-6
        t = np.array(costs)
        x *= np.sign(t)[:,None]
        w = np.zeros(dim)
        for _ in range(15):
            q = 1/(1+np.exp(np.clip(x@w,-60,60)))
            residual = (abs(t)*q)@x-w
            H = np.eye(dim)+x.T@((abs(t)*q*(1-q))[:,None]*x)
            w += np.linalg.lstsq(H,residual,rcond=None)[0]
        return np.rint(1.e5*w/max(sum(abs(w)),1.e-9)).astype(int).tolist()
    a,b = fit(branch,19),fit(repair,27)
    g = gcd(100000,*a,*b)
    policy = dict(branch=[x//g for x in a],priority=[x//g for x in b],scale=100000//g)
    return policy,dict(branch=len(branch),priority=len(repair))


def verify(inputs,base,reference):
    data = read(inputs)
    all_rows = {r["key"]:r for r in data}
    check(len(data)==len(all_rows)==639,"unique identifiers")
    proofs = read(reference)
    check(len(proofs)==len(data),"reference count")
    cases = {}
    for row,doc in zip(data,proofs,strict=True):
        r = doc["proof"]
        check(row==dict(key=doc["key"],spec=r["spec"],bits=r["bits"]),"training identity")
        cases[row["key"]] = Replay(r)
    info = read(base/"run.json")
    check(info["source"]==sha256(inputs.read_bytes()).hexdigest(),"input bytes")
    check(info["variant"]=="continuous" and info["order"]==list(range(5)), "unexpected run")
    def one(n,i):
        return [int(j==i) for j in range(n)]
    check(info["initial"]==dict(branch=one(19,9),priority=one(27,9),scale=1)
          and info["probe"]==dict(branch=one(19,18),priority=one(27,5),scale=1),"anchor policies")
    model=info["initial"]
    books = {}
    count=0
    checks=[]
    for stage,k in enumerate(info["order"],1):
        stage_data = read(base/f"stage-{stage}.json")
        for r in data:
            if r["spec"]["family"] in GROUPS[k]:
                books[r["key"]]=[]
        check(tuple(stage_data["families"])==GROUPS[k] and stage_data["count"]==len(books),
              "curriculum")
        check(len(stage_data["updates"])==3,"turn count")
        for number,item in enumerate(stage_data["updates"]):
            proposed = item["proposed"]
            intended,examples = derive(cases,books) if number else (info["probe"],None)
            check(examples==item["examples"] and proposed==intended,"reconstructed direction")
            check(item["prior"]==sha256(json.dumps(model,sort_keys=True,separators=(",",":")).encode()).hexdigest(),
                  "wrong parent model")
            for key,records in item["new"].items():
                for obs in records:
                    path=tuple(map(int,obs["path"]))
                    check(path not in books[key],"duplicate outcome")
                    ticket=cases[key].trial(path)
                    check(ticket["cost"]==obs["cost"] and ticket["coords"]==obs["coords"],"observed trial")
                    books[key].append(path)
            rectangle_list = [r for name,seen in books.items() for r in boxes(cases[name],seen,model,proposed)]
            cert = scan(rectangle_list)
            check(cert==item["certificate"] and cert["least"]==len(books),f"incorrect optimum {cert}")
            check(item["batches"][-1]["boxes"]==len(rectangle_list),"rectangle count")
            count += sum(r["fresh"] for r in item["batches"])
            check(count==sum(map(len,books.values()))==item["measure"]["measured"],"queries")
            new = weight_step(model,proposed,cert["x"],cert["y"])
            check(new==item["chosen"] and (new!=model)==item["changed"],"weight update")
            model=new
            decisions = {t:cases[t].run(model) for t in books}
            check(all(p in books[key] for key,paths in decisions.items() for p in paths),"unobserved winner")
            check(sum(cases[key].trial(p)["loss"]>1 for key,paths in decisions.items()
                      for p in paths)==cert["loss"],"wrong loss")
            checks.append(dict(tested=count,loss=cert["loss"],optima=cert["count"],boxes=len(rectangle_list)))
        check(model==read(base/f"checkpoint-{stage}.json"),"checkpoint")
        print("verified",stage,count,cert["loss"],flush=True)
    return dict(nodes=sum(c.lower for c in cases.values()),records=len(cases),checks=checks)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs",type=Path,default=Path("results/correction-inputs.json"))
    p.add_argument("--base",type=Path,required=True)
    p.add_argument("--reference",type=Path,required=True)
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    result=verify(args.inputs,args.base,args.reference)
    if args.out:
        with args.out.open("x") as f:
            json.dump(result,f,sort_keys=True,separators=(",",":"))
            f.write("\n")
    print("Independent geometry, observations and optima checked",result["nodes"],"proof nodes")
