"""Transfer to exact one-step and block prediction at weighted signal grids."""
from dataclasses import asdict
from pathlib import Path
from hashlib import sha256
from time import process_time,perf_counter
import argparse
import json
import numpy as np
from .scan import check
from .scan_search import save,read
from .signal import geometry,Spec,check_signal
from .section_model import Rule,scaled
from .train_section import SEEDS,MODES,STEPS,dataset
from .slice_data import describe,expense
from .slices import Run,options
from .bit_budget import cut

RULES=("mrv","mrv-span","span","corner","tail","spread","mrv-spread")
BUDGET=dict(sections=512,pairs=200_000,blends=16_384)
TIMED=("mrv","mrv-span","span","corner","tail","spread","mrv-spread",
       "learn-0-101","learn-768-101","linear-101","blind-101","evolve-101")
REPS=3


def tasks(seed):
    check(len(seed)==40 and set(seed)<=set("0123456789abcdef"),"use full freeze revision")
    for family in ("forecast","block"):
        for k in (5,8,11,14,17):
            for s in (5,6,7):
                n=k+s
                for kind in ("even","unequal"):
                    key=f"{family}-{k:02}-{n:02}-{kind}"
                    offsets=(1,) if family=="forecast" else (1,2,3)
                    w=()
                    if kind=="unequal":
                        tag=f"{seed}/{k}/{n}"
                        w=tuple(8+b%9 for b in sha256(tag.encode()).digest()[:n+1])
                    yield key,Spec(k,n,offsets,w)


class Memory:
    def __init__(self,src):
        x,y,mask,_=dataset(src)
        z=np.where(mask,y,np.inf)
        cost=z/z.min(axis=1,keepdims=True)
        self.target=np.log(np.minimum(5.,cost[mask]))
        self.keys=x[mask]
        self.distances=self.matches=0
        self.norm=(self.keys**2).sum(axis=1)
        self.scale=np.arange(len(self.norm))*1.e-12

    def __call__(self,points,axes,gain):
        q=scaled(describe(points,axes,gain))
        distances=(q*q).sum(axis=1,keepdims=True)+self.norm-2*(q@self.keys.T)
        self.distances+=distances.size
        self.matches+=int((np.min(distances,axis=1)<1.e-12).sum())
        # Lexicographic row-index tie break at eight decimal places.
        ranking=np.rint(distances*1.e8)+self.scale*1.e8
        chosen=np.argpartition(ranking,4,axis=1)[:,:5]
        score=self.target[chosen].sum(axis=1)
        return axes[int(np.argmin(np.rint(score*1.e9)))]


def population(src):
    result={name:name for name in RULES}
    result["memory"]=Memory(src.parent/"section-source")
    result["lookahead"]="lookahead"
    for seed in SEEDS:
        for name in MODES:
            trial=read(src/f"{name}-{seed}.json")
            check(trial["seed"]==seed and trial["mode"]==name,"mismatched training")
            times=(0,STEPS,2*STEPS,3*STEPS) if name=="learn" else (3*STEPS,)
            for t in times:
                key=f"learn-{t}-{seed}" if name=="learn" else f"{name}-{seed}"
                result[key]=Rule(trial["checkpoints"][str(t)],name=="blind")
    check(all(np.array_equal(x,Rule.load().w[k]) for k,x in result["learn-768-101"].w.items()),
          "wrong release")
    return result


class Exhausted(Exception):
    pass


class Bounded(Run):
    def descend(self,points,free,gain,assignment,actions=None):
        if any(self.totals[field]>=cap for field,cap in BUDGET.items()):
            raise Exhausted
        return super().descend(points,free,gain,assignment,actions)


class Lookahead(Bounded):
    """Inspect one actual child per axis. Reuse the selected first child."""
    def __init__(self,g):
        super().__init__(g,self.plan,"middle",record=True)
        self.cache=None
        self.totals["previews"]=0

    def plan(self,points,axes,gain):
        spec=self.spec
        best=None
        self.cache=None
        for axis in axes:
            t=next(self.ordered(points,axis,gain))
            child=cut(points,spec.n,spec.k,spec.size-len(axes),gain,axis.index,t,self.totals)
            self.totals["previews"]+=1
            if any(self.totals[k]>=limit for k,limit in BUDGET.items()):
                raise Exhausted
            after=options(child,tuple(z.index for z in axes if z!=axis),gain,self.totals)
            done=not after and axis.width==1
            work=len(child)*axis.width
            score=(not done,work,axis.width,axis.span,axis.index)
            if best is None or score<best:
                best=score
                self.cache=axis,t,child,after
            if done:
                break
        return self.cache[0]

    def follow(self,points,free,gain,assignment,x):
        if len(free)==1:
            return super().follow(points,free,gain,assignment,x)
        axis,first,child,choices=self.cache
        self.cache=None
        rest=tuple(j for j in free if j!=x.index)
        for i,t in enumerate(self.ordered(points,x,gain)):
            nxt=list(assignment)
            nxt[x.index]=t
            if i:
                child=cut(points,self.spec.n,self.spec.k,self.spec.size-len(free),
                          gain,x.index,t,self.totals)
                choices=None
            else:
                check(x==axis and t==first,"different preview")
            found=self.descend(child,rest,gain,nxt,choices)
            if found:
                return found
        return None


def solve(g,agent,chart="center",max_bits=80):
    if isinstance(agent,Memory):
        agent.distances=agent.matches=0
    solver=Lookahead(g) if agent=="lookahead" else Bounded(g,agent,"middle",chart,record=True)
    try:
        out=solver.solve(max_bits=max_bits)
        status="success"
    except Exhausted:
        out=dict(result=None,work=solver.totals,trace=solver.history)
        status="cap"
    except (OverflowError,ValueError,ArithmeticError) as err:
        status="bit-limit" if str(err)=="bit budget exhausted" else "error"
        out=dict(result=None,work=solver.totals,trace=solver.history,error=str(err))
    if isinstance(agent,Memory):
        out.update(distances=agent.distances,matches=agent.matches)
    out["status"]=status
    out["expense"]=expense(out["work"])
    return out


def order(names,tag):
    return sorted(names,key=lambda m:sha256((tag+"/"+m).encode()).digest())


def examine(key,spec,agents,seed):
    cpu,wall=process_time(),perf_counter()
    g=geometry(spec)
    work=dict(support=g.support,norm=str(g.real),limit=str(g.limit),near=g.near,
              examined=g.examined,vertices=[v for v,_,_ in g.points])
    price=dict(setup_cpu=process_time()-cpu,setup_elapsed=perf_counter()-wall,clocks={})
    reports={}
    thresholds={}
    errors={}
    tag=seed+"/"+key
    for name in order(agents,tag):
        cpu,wall=process_time(),perf_counter()
        report=solve(g,agents[name])
        price["clocks"][name]=dict(cpu=process_time()-cpu,elapsed=perf_counter()-wall)
        reports[name]=report
        if report["result"]:
            v=report["result"]
            thresholds[name]=v["bits"]
            try:
                check_signal(spec,v["x"],1<<v["bits"],g.limit)
            except ValueError as err:
                errors[name]=str(err)
        elif report["status"]!="cap":
            errors[name]=report["error"]
    values=set(thresholds.values())
    if len(values)!=1:
        errors["thresholds"]=thresholds
    threshold=next(iter(values)) if len(values)==1 else None
    return dict(key=key,spec=asdict(spec),geometry=work,bits=threshold,methods=reports,
                errors=errors),price


def manifest(src,source,seed,cases,actors):
    paths=[Path("algofoundry")/(stem+".py") for stem in (
        "signal","slices","slice_data","bit_budget","scan","scan_search","section_model",
        "section_trial","train_section")]
    paths.append(Path("algofoundry/guard_runtime.py"))
    paths.extend(map(Path,["model/section.json","model/section.safetensors","bench/section_milp.py",
              "docs/section-plan.md","docs/section-development.md","docs/section-freeze.md",
              "docs/forecast-law.md"]))
    def hashed(root):
        return {f.name:sha256(f.read_bytes()).hexdigest() for f in sorted(root.glob("*.json"))}
    return dict(seed=seed,files={str(q):sha256(q.read_bytes()).hexdigest() for q in paths},
                costs=BUDGET,source=hashed(source),fitted=hashed(src),cases=[k for k,_ in cases],
                actors=list(actors),timed=TIMED,reps=REPS)


def time_case(seed,agents,key,spec,expected):
    rows=[]
    for j in range(REPS):
        for label in order(TIMED,f"{seed}/{key}/clock/{j}"):
            cpu,wall=process_time(),perf_counter()
            g=geometry(spec)
            start,when=process_time(),perf_counter()
            out=solve(g,agents[label])
            done,end=process_time(),perf_counter()
            match=out==expected["methods"][label]
            rows.append(dict(name=label,round=j,full=done-cpu,search=done-start,
                             wall=end-wall,search_wall=end-when,matched=match,
                             difference=None if match else out))
    return rows


def validate_existing(out,info,cases):
    # Reject changed manifests before creating or writing any result files.
    path=out/"inputs.json"
    check(path.is_file() and read(path)==json.loads(json.dumps(info)),"missing or stale manifest")
    for key,spec in cases:
        current=out/(key+".json")
        if current.exists():
            known=read(current)
            check(known["key"]==key and known["spec"]==json.loads(json.dumps(asdict(spec))) and
                  set(known["methods"])==set(info["actors"]),"stale or partial case")


def run(src,seed,out,cost,timing,resume):
    start,wall=process_time(),perf_counter()
    cases=list(tasks(seed))
    actors=population(src)
    info=manifest(src,src.parent/"section-source",seed,cases,actors)
    if timing or resume and out.exists():
        validate_existing(out,info,cases)
    if timing:
        from .guard_runtime import runtime
        env=runtime()
        check(cost is not None and out.is_dir(),"missing comparison folder")
    else:
        out.mkdir(parents=True,exist_ok=resume)
    save(out/"inputs.json",info)
    if cost:
        cost.mkdir(parents=True,exist_ok=resume)
        ref=sha256((out/"inputs.json").read_bytes()).hexdigest()
        if (cost/"setup.json").exists():
            prior=read(cost/"setup.json")
            check(prior["inputs"]==ref and prior["runtime"]==(env if timing else None),
                  "cost manifest mismatch")
        if not (cost/"setup.json").exists():
            save(cost/"setup.json",dict(cpu=process_time()-start,elapsed=perf_counter()-wall,
                                        inputs=ref,runtime=env if timing else None))
    for key,spec in cases:
        path=key+".json"
        if timing:
            if spec.noise or spec.size!=7:
                continue
            identity=dict(inputs=sha256((out/"inputs.json").read_bytes()).hexdigest(),runtime=env,
                          result=sha256((out/path).read_bytes()).hexdigest())
            if resume and (cost/path).exists():
                known=read(cost/path)
                check(known["identity"]==identity and [(r["round"],r["name"]) for r in known["rows"]]==
                      [(j,m) for j in range(REPS) for m in order(TIMED,f"{seed}/{key}/clock/{j}")],
                      "wrong timing data")
                continue
            rows=time_case(seed,actors,key,spec,read(out/path))
            save(cost/path,dict(identity=identity,rows=rows))
            print(key,"fresh solves",len(rows),flush=True)
            continue
        if resume and (out/path).exists() and (not cost or (cost/path).exists()):
            known=read(out/path)
            check(known["key"]==key and set(known["methods"])==set(actors),"partial case")
            continue
        data,clocks=examine(key,spec,actors,seed)
        save(out/path,data)
        if cost:
            save(cost/path,clocks)
        print(key,"bits",data["bits"],"errors",len(data["errors"]),"vertices",len(data["geometry"]["vertices"]),
              "incomplete",sum(z["result"] is None for z in data["methods"].values()),
              *(data["methods"][m]["expense"] for m in ("mrv","corner","learn-0-101",
                  "learn-768-101")),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--src",type=Path,default=Path("results/section-fit"))
    parser.add_argument("--seed",required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--cost",type=Path)
    parser.add_argument("--timing",action="store_true")
    parser.add_argument("--resume",action="store_true")
    run(**vars(parser.parse_args()))
