"""Compare frozen single-proposal policies at a certified dyadic depth."""
from dataclasses import asdict,dataclass
from pathlib import Path
from hashlib import sha256,sha512
from time import perf_counter,process_time
import argparse

from .scan import check
from .scan_search import read,save
from .round_space import Request,exchange
from .rounding import FIXED,frame,proposal
from .round_model import Actor
from .round_controls import DIRECT,Memory,direct,raw_chart
from .round_sparse import Sparse
from .round_joint import protect,amended
from .train_joint import METHODS as JOINT_MODES,INPUTS
from .round_exact import threshold,polytope,certificate,LIMITS
from .train_round import MODES,DEFAULT_STEPS,SEEDS,load_sets
from verification.round_proof import verify


NUMBER=64
FAMILIES=("change","missing")
PHASES=("standard","unequal","shift")
DEGREES=(4,7,10,13,16,20,24)
DIMENSIONS=(4,5,6,7,8)
REF=("corner","mrv-span","tail")


def experiments(seed,fixture=False):
    check(len(seed)==40 and set(seed)<=set("0123456789abcdef"),"full revision required")
    for k in ((2,3) if fixture else DEGREES):
        for s in ((3,) if fixture else DIMENSIONS):
            raw=sha512(f"{seed}/rounding/{k}/{s}".encode()).digest()
            for profile in PHASES:
                limits=tuple(8+x%13 for x in raw[:k+s+1]) if profile=="unequal" else ()
                for family in FAMILIES:
                    lag={"change":1,"missing":2}[family] if profile=="shift" else {"change":2,"missing":1}[family]
                    key=f"{family}-{k:02}-{s:02}-{profile}"
                    yield key,Request(family,k,s,lag,limits)


@dataclass(frozen=True)
class Extension:
    rule:object
    kind:str


def add_extension(root,dossier,bank):
    meta=read(root/"round-joint/inputs.json")
    check(meta["inputs"]==list(INPUTS) and set(meta["methods"])==set(JOINT_MODES) and
          set(meta["seeds"])==set(SEEDS) and meta["records"]==dossier,
          "different refit examples")
    for key in ("first","smallest","tournament","learn-288-101"):
        bank["defer-"+key]=Extension(bank[key],"defer")
    for seed in SEEDS:
        primary=read(root/"round-fit"/f"learn-{seed}.json")
        for kind in JOINT_MODES:
            fit=read(root/"round-joint"/f"{kind}-{seed}.json")
            check(fit["seed"]==seed and fit["input"]==kind and
                  fit["checkpoints"]["0"]==primary["checkpoints"]["0"] and
                  [r[:2]+r[3:] for r in fit["history"]]==[r[:2]+r[3:] for r in primary["history"]],
                  "different refit trajectory")
            for t in ((0,96,192,288) if kind=="joint" else (288,)):
                key=f"{kind}-{t}-{seed}"
                w=fit["checkpoints"][str(t)]
                if key=="joint-288-101":
                    check(read("model/round-joint.json")["weights"]==w,"refit deployment drift")
                bank[key]=Extension(Actor(w),kind)


def validate_program(short,dossier):
    check({name+".json":value for name,value in short["files"].items()}==dossier,
          "different program inputs")


def actors(root,cache):
    result={key:key for key in FIXED+DIRECT}
    count=NUMBER
    groups,dossier=load_sets(root/"round-source",cache,count)
    result["memory"]=Memory(groups)
    short=read(root/"round-short.json")
    validate_program(short,dossier)
    for j,rec in enumerate(short["sequence"]):
        result[f"short-{j}"]=Sparse(rec["rule"])
    check(short["sequence"][-1]["rule"]==read("model/round-short.json")["weights"],
          "program drift")
    info=read(root/"round-fit/inputs.json")
    steps=info["steps"]
    check(steps==DEFAULT_STEPS and set(info["modes"])==set(MODES) and
          set(info["seeds"])==set(SEEDS) and info["records"]==dossier,
          "training inventory")
    for seed in SEEDS:
        for mode in MODES:
            record=read(root/"round-fit"/f"{mode}-{seed}.json")
            check(record["seed"]==seed and record["mode"]==mode and record["steps"]==steps,"fit label")
            for t in (range(0,steps*3+1,steps) if mode=="learn" else [3*steps]):
                tag=f"learn-{t}-{seed}" if mode=="learn" else f"{mode}-{seed}"
                params=record["checkpoints"][str(t)]
                result[tag]=Actor(params)
                if mode=="learn" and seed==101 and t==steps*3:
                    check(read("model/round.json")["weights"]==params,"deployment drift")
    check(len(result)==102,"wrong primary population")
    add_extension(root,dossier,result)
    for key in ("smallest","tournament","learn-0-101","learn-288-101"):
        result["raw-"+key]=Extension(result[key],"raw")
    check(len(result)==140,"wrong extended population")
    return result


def identity(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def bounds_record(root):
    names=[Path("algofoundry")/(v+".py") for v in (
        "round_dag","round_space","rounding","round_exact","round_model","round_sparse",
        "round_source","round_trial","round_controls","train_round","round_joint","train_joint","slices",
        "noise_proof","bit_budget","scan","scan_search","section_model","slice_data")]
    names+=list(map(Path,("docs/rounding-plan.md","docs/rounding-training.md","docs/rounding-math.md",
            "docs/rounding-freeze.md","docs/missing-law.md","docs/missing-algorithm.md",
            "model/round-joint.json","model/round-joint.safetensors","docs/rounding-joint.md",
            "model/round.json","model/round.safetensors","model/round-short.json","model/section.json",
            "kernels/round_sparse.cpp","bench/missing_panel.py","bench/round_agents.py","bench/round_milp.py",
            "algofoundry/guard_runtime.py","verification/missing.py","verification/missing_constants.py",
            "verification/round_proof.py","verification/missing_panel.py")))
    source={str(k):identity(k) for k in names}
    records=sorted((root/"round-source").glob("*.json"))+sorted((root/"round-fit").glob("*.json"))
    records+=sorted((root/"round-joint").glob("*.json"))
    records.append(root/"round-short.json")
    return source,{str(p.relative_to(root)):identity(p) for p in records}


def resolve(opt,region):
    trials={}
    for actor in REF:
        t=threshold(region,actor)
        trials[actor]=t
        if t["status"]=="success":
            c=certificate(opt,region,t,actor)
            nodes=verify(c)
            return dict(trials=trials,bits=t["bits"],policy=actor,proof=c,nodes=nodes)
    return dict(trials=trials,bits=None,policy=None,proof=None,nodes=None)


def attempt(opt,model_input,gain,actor):
    if isinstance(actor,Extension):
        if actor.kind=="raw":
            return raw_chart(opt,model_input,gain,actor.rule)
        if actor.kind=="defer":
            return protect(opt,model_input,gain,actor.rule)
        return amended(opt,model_input,gain,actor.rule,actor.kind=="blank")
    if isinstance(actor,Memory):
        actor.reset()
    if isinstance(actor,str) and actor in DIRECT:
        return direct(opt,gain,actor)
    out=proposal(opt,model_input,gain,actor)
    if isinstance(actor,Memory):
        out["distances"]=actor.distances
        out["matches"]=actor.matches
    return out


def ordered(agents,prefix):
    return sorted(agents,key=lambda key:sha256(f"{prefix}/{key}".encode()).digest())


def trial(name,spec,agents,seed):
    cpu,wall=process_time(),perf_counter()
    opt=exchange(spec)
    f=frame(opt)
    timing=dict(input_cpu=process_time()-cpu,input_wall=perf_counter()-wall)
    cpu,wall=process_time(),perf_counter()
    region=polytope(opt)
    evidence=resolve(opt,region)
    timing.update(reference_cpu=process_time()-cpu,reference_wall=perf_counter()-wall,actors={})
    out=dict(key=name,spec=asdict(spec),threshold=evidence,real=str(opt.real),limit=str(opt.limit),
             geometry=dict(support=opt.support,exchange=len(opt.path),edges=region.edges,
                           bases=region.bases,vertices=len(region.points),simple=region.simple),
             methods={})
    if evidence["bits"] is None:
        return out,timing
    gain=1<<evidence["bits"]
    for key in ordered(agents,f"{seed}/single/{name}"):
        cpu,wall=process_time(),perf_counter()
        answer=attempt(opt,f,gain,agents[key])
        timing["actors"][key]=dict(cpu=process_time()-cpu,wall=perf_counter()-wall)
        out["methods"][key]=answer
    return out,timing


def run(src,cache,seed,out,cost=None,resume=False,fixture=False):
    cpu,wall=process_time(),perf_counter()
    cases=dict(experiments(seed,fixture))
    agents=actors(src,cache)  # fixtures also load and verify the full population
    files,records=bounds_record(src)
    manifest=dict(seed=seed,fixture=fixture,files=files,records=records,methods=list(agents),
                  cases=list(cases),limits=LIMITS)
    if resume:
        check(read(out/"inputs.json")==manifest,"stale study")
        if cost:
            check(read(cost/"setup.json")["manifest"]==identity(out/"inputs.json"),"stale clocks")
        for k,s in cases.items():
            p=out/(k+".json")
            if p.exists():
                r=read(p)
                check(r["key"]==k and Request.parse(r["spec"])==s and
                      (r["threshold"]["bits"] is None or set(r["methods"])==set(agents)),"stale case")
    out.mkdir(parents=True,exist_ok=resume)
    save(out/"inputs.json",manifest)
    if cost:
        cost.mkdir(parents=True,exist_ok=resume)
        if not (cost/"setup.json").exists():
            save(cost/"setup.json",dict(cpu=process_time()-cpu,wall=perf_counter()-wall,
                                       manifest=identity(out/"inputs.json")))
    for name,spec in cases.items():
        file=name+".json"
        if resume and (out/file).exists() and (not cost or (cost/file).exists()):
            continue
        record,price=trial(name,spec,agents,seed)
        save(out/file,record)
        if cost:
            save(cost/file,price)
        print(name,record["threshold"]["bits"],"nodes",record["threshold"]["nodes"],
              "vertices",record["geometry"]["vertices"],
              "valid",sum(x["success"] for x in record["methods"].values()),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--src",type=Path,default=Path("results"))
    p.add_argument("--cache",type=Path,required=True)
    p.add_argument("--seed",required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cost",type=Path)
    p.add_argument("--fixture",action="store_true")
    p.add_argument("--resume",action="store_true")
    run(**vars(p.parse_args()))
