"""Prospective noisy-field panel. Keep depth search and fixed-depth controls separate."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json

from .field_agents import Panel
from .qwen_policy import BATCH,Engine,Model,SHA256,batch
from algofoundry.fields import suite
from algofoundry.precision_search import prepare_problem,search
from algofoundry.response_solver import threshold
from algofoundry.scan_search import read,save
from algofoundry.train_correction import clock,duration
from algofoundry.two_attempts import Task,require
from verification.fields import verify

METHODS=("ascending","volume","initial","trained","intervention")
CAP=20000


def digest(file):
    return sha256(Path(file).read_bytes()).hexdigest()


def manifest(seed,fixture,items,names):
    files=["algofoundry/"+k+".py" for k in (
        "fields","precision_search","incident","prediction","adjacent","adjacent_signals",
        "two_attempts","train_correction","response_solver","rounding","round_space",
        "influence","predict","marginal","marginal_controls","scan_search")]
    files+=["bench/"+k+".py" for k in ("field_agents","field_trial","qwen_policy","frozen_qwen")]
    files+=["verification/fields.py","verification/round_proof.py","results/field-memory.json",
            "model/correction.json","model/intervention.json","model/marginal.safetensors",
            "model/marginal.json","results/marginal-controls.json",
            "results/marginal-fit/evolve-101.json"]
    for k in ("combined","calibrate","retune"):
        files.append(f"results/influence/full/{k}.json")
    files+=list(map(str,sorted(Path("results/correction/fits").glob("*/checkpoint-*.json"))))
    return dict(seed=seed,fixtures=fixture,agents=names,unknown=METHODS,cap=CAP,proposals=2,
        frozen=SHA256,batch=BATCH,keys=[r["key"] for r in items],files={k:digest(k) for k in files})


def measure(item,seed,panel):
    key=item["key"]
    mark=clock()
    opt,root=prepare_problem(item["spec"])
    timing=dict(real=duration(mark),unknown={},verify={})
    solutions={}
    common=None
    # All five start from the same real optimum. No decision receives
    # the witness, bit count, earlier run's history or its integer prices.
    for name in sorted(METHODS,key=lambda k:sha256(f"{seed}/{key}/depth/{k}".encode()).digest()):
        tick=clock()
        if name=="ascending":
            r=threshold(opt,root,max_subproblems=CAP)
        else:
            w=None if name=="volume" else panel.fits[name]
            r=search(opt,root,w,cap=CAP)
        timing["unknown"][name]=duration(tick)
        proof=r.pop("proof")
        if proof is not None:
            tick=clock()
            r["nodes_below"]=verify(proof)
            timing["verify"][name]=duration(tick)
            r["numerator"]=proof.pop("x")
            if common is None:
                common=proof
            else:
                require(common==proof,"incompatible precision proofs")
        solutions[name]=r
    result=dict(key=key,spec=item["spec"],root_pivots=root.pivots,unknown=solutions)
    if common is None:
        result["status"]="unresolved"
        return result,timing
    result["status"]="success"
    mark=clock()
    proto=Task(opt,common["bits"])
    timing["state"]=duration(mark)
    result["order"]=proto.sensors.order
    result["agents"],timing["agents"]=panel.compare(proto,seed,key)
    common.pop("spec")
    result["reference"]=common
    require(not proto.log and not proto.nodes,"evaluation mixed method histories")
    return result,timing


def regular(seed,out,timing,fixture):
    items=list(suite(seed,fixture))
    require(len({json.dumps(r["spec"],sort_keys=True) for r in items})==len(items),
            "repeated generated task")
    mark=clock()
    panel=Panel(read("results/field-memory.json"))
    load=duration(mark)
    logs=out/"cases"
    clocks=timing/"cases"
    for p in (logs,clocks):
        p.mkdir(exist_ok=True,parents=True)
    settings=manifest(seed,fixture,items,panel.names)
    save(out/"run.json",settings)
    if not (timing/"load.json").exists():
        save(timing/"load.json",load)
    for i,row in enumerate(items):
        key=row["key"]
        target=logs/(key+".json")
        elapsed=clocks/target.name
        if target.exists() and elapsed.exists():
            previous=read(target)
            require(previous["key"]==key and json.dumps(previous["spec"],sort_keys=True)==
                    json.dumps(row["spec"],sort_keys=True) and read(elapsed)["digest"]==digest(target),
                    "inconsistent checkpoint")
            continue
        data,t=measure(row,seed,panel)
        save(target,data)
        save(elapsed,dict(digest=digest(target),**t))
        if not (i+1)%12 or i+1==len(items):
            print(i+1,"measurements completed",flush=True)


def frozen(seed,out,timing,fixture,model):
    items=list(suite(seed,fixture))
    report=read(out/"run.json")
    require(report["seed"]==seed and report["fixtures"]==fixture and
            report["keys"]==[r["key"] for r in items],"different frozen suite")
    for filename,expected in report["files"].items():
        require(digest(filename)==expected,"changed panel inputs")
    tasks=[]
    for row in items:
        ref=read(out/"cases"/(row["key"]+".json"))
        require(ref["key"]==row["key"] and ref["status"]=="success","incomplete depth panel")
        tasks.append((row["key"],row["spec"],ref["reference"]["bits"]))
    logs=out/"frozen"
    clocks=timing/"frozen"
    for p in (logs,clocks):
        p.mkdir(exist_ok=True,parents=True)
    pending=[]
    for i in range(0,len(tasks),BATCH):
        group=tasks[i:i+BATCH]
        name=f"{i//BATCH:03}.json"
        if (logs/name).exists() and (clocks/name).exists():
            saved=read(logs/name)
            require(set(saved)=={k for k,_,_ in group} and
                    digest(logs/name)==read(clocks/name)["digest"],"inconsistent frozen batch")
        else:
            pending.append((name,group))
    if not pending:
        return
    mark=clock()
    engine=Engine(Model(model))
    load=duration(mark)
    run_number=len(list(timing.glob("qwen-load-*.json")))
    save(timing/f"qwen-load-{run_number:03}.json",dict(cost=load,prefix=engine.common,model=SHA256,
         starts_at=pending[0][0]))
    for name,group in pending:
        mark=clock()
        original=[Task(prepare_problem(spec)[0],b) for k,spec,b in group]
        setup=duration(mark)
        mark=clock()
        before=(engine.issued,engine.padded,engine.queries)
        attempts=batch(engine,original)
        duration_batch=duration(mark)
        output={k:v for (k,_,_),v in zip(group,attempts,strict=True)}
        save(logs/name,output)
        save(clocks/name,dict(setup=setup,time=duration_batch,tokens=engine.issued-before[0],
             padded=engine.padded-before[1],prompts=engine.queries-before[2],digest=digest(logs/name)))
        print(name,"processed",len(group),"cases",flush=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--seed",required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    p.add_argument("--fixture",action="store_true")
    p.add_argument("--frozen",type=Path,metavar="GGUF",help="run only the extra language model")
    args=p.parse_args()
    if args.frozen is not None:
        frozen(args.seed,args.out,args.timing,args.fixture,args.frozen)
    else:
        regular(args.seed,args.out,args.timing,args.fixture)
