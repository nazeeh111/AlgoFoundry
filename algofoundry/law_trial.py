"""Compare learned and fixed reconstruction from scalar teachers.

For each method we first stop the teacher at eight labels. A fresh replay
without the cap checks whether failure was due to a lack of budget. Only
ordinary scalar observations enter the learner. Results are saved after
each case, so long runs can be resumed on identical frozen bytes.
"""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from time import process_time,perf_counter
import argparse
import gzip
import json
from .interaction import require,encode
from .train_laws import pack,SEEDS,POLICY_CUTS
from .learn_interactions import write
from .score_families import FAMILIES,PROBE_FAMILIES,reference,scalar,choose,probe
from .distinguish import Program,separate
from .extend import fit4
from .laws import Completion,choice
from .edit_inputs import generator

SIZES={k:16 for k in FAMILIES}
SIZES["hardest"]=2
N_ORDER=256


def read(path):
    return json.loads(Path(path).read_bytes())


def panel(seed,root=Path("results/laws")):
    """Separate streams for families and distinct realized presentations."""
    used=set()
    # Reject any match to a ten-score training vector. The expression
    # learner sees a subset of this signature. Individual trees recur
    # intentionally. The ordering policy has its own overlap audit.
    from .laws import P,Y
    from .realize import parents
    profile_rows=read(root/"profiles.json")["items"]
    known={tuple(r["observed"]) for r in profile_rows}
    for name in FAMILIES:
        rng=generator(seed,"expressions/"+name)
        for j in range(SIZES[name]):
            for _ in range(100):
                task=choose(rng,name,j)
                signature=json.dumps(reference(task).payload(),sort_keys=True)
                profile=tuple(scalar(task,parents(t)) for t in P+Y)
                if signature not in used and profile not in known:
                    used.add(signature)
                    break
            else:
                raise ValueError("case generation exhausted")
            yield f"{name}-{j:02}",name,task


def options(root):
    source=read(root/"connected.json")["versions"]
    learned=read(root/"selected.json")
    w=read(root/"order-selected.json")["weights"]
    prior=read(root/"order.json")[str(SEEDS[0])]["weights"]["0"]
    final=lambda x:choice(w,x)
    fresh=lambda x:choice(prior,x)
    return {
        "initial":(source["0"],fresh),
        "stage32":(source["32"],final),
        "stage64":(source["64"],final),
        "stage75":(source["75"],final),
        "stage76":(source["76"],final),
        "stage80":(source["80"],final),
        "stage96":(source["96"],final),
        "stage128":(source["128"],final),
        "final":(learned,final),
        "path":(learned,"path"),
        "fork":(learned,"fork"),
        "order_only":(None,final),
        "direct":(None,"path"),
        "formula":("formula",final),
        "raw":(read(root/"raw.json")["versions"]["160"],"path"),
        "aligned80":(dict(read(root/"raw.json")["versions"]["80"],align=True),final),
        "aligned160":(dict(read(root/"raw.json")["versions"]["160"],align=True),final),
        **{tag:(read(root/(tag+".json"))["versions"]["160"],final)
           for tag in ("smaller","shuffled","repeat")}
    }


class Limit(Exception):
    pass


def acquire(task,law,order,limit):
    queries=[]
    def oracle(parent):
        if len(queries)==limit:
            raise Limit()
        observed=scalar(task,parent)
        queries.append([parent,observed])
        return observed
    try:
        model,log=fit4(oracle,policy=order,evaluator=lambda f:Completion(f,law))
    except Limit:
        return None,dict(capped=True,asked=queries)
    require(len(log["history"])==len(queries),"missing measurement")
    return model,dict(capped=False,asked=queries,log=log)


def run_case(task,arms):
    answers={}
    true_model=reference(task)
    true_program=Program.of(true_model)
    for name,(law,order) in arms.items():
        m,first=acquire(task,law,order,8)
        if first["capped"]:
            m,rec=acquire(task,law,order,10)
            require(rec["asked"][:8]==first["asked"] and m is not None,"different acquisition order")
        else:
            rec=first
        detail=rec["log"]
        try:
            candidate=Program.of(m)
        except ValueError as exc:
            exact=False
            proof={"rejected":str(exc)}
        else:
            proof=separate(true_program,candidate)
            exact=not proof["different"]
        sample=[-1,0,0,1,1,3,4,5]
        tests=[[],[2],[1,2],[3,4,6],[1,2,3,4,5,6,7]]
        edits=[m.response(sample,r) for r in tests]
        if exact:
            require(edits==[scalar(task,sample,r) for r in tests],"incorrect marked answer")
        answers[name]=dict(valid=exact,at_eight=exact and not first["capped"],capped=first["capped"],
                           labels=len(rec["asked"]),proof=proof,edits=encode(edits),
                           history=detail["history"],predictions=detail["predictions"],
                           tests=detail["tests"],deductions=detail["deductions"],model=m.payload())
    return answers


def training_prior():
    # Exact optimal action for the finite training distribution, without
    # access to held-out labels. Integrate out the two nuisance offsets.
    multiplicity=defaultdict(Counter)
    for w in range(1,6):
        for b in range(1,6):
            d=w+b
            for first in range(-5,6):
                for second in range(-5,6):
                    if first==second:
                        continue
                    for same in range(-5,6):
                        value=w*first+b*second
                        multiplicity[d,value,d*same]["path"]+=1
                        multiplicity[d,d*same,value]["fork"]+=1
    return {x:"path" if row["path"]>=row["fork"] else "fork" for x,row in multiplicity.items()}


def orders(seed,root):
    prior=training_prior()
    policy=read(root/"order.json")
    methods={f"{s}-{t}":policy[str(s)]["weights"][str(t)] for s in SEEDS for t in POLICY_CUTS}
    out={}
    for family in PROBE_FAMILIES:
        rng=generator(seed,"policy/"+family)
        rows=[]
        counts=Counter()
        for j in range(N_ORDER):
            a,b,d,u,v,x,y=probe(rng,family,j)
            require((d*x!=u*u)+(d*y!=v*v)==1,"ambiguous label")
            correct="path" if d*x!=u*u else "fork"
            moves={k:choice(w,[a,b,d,u,v]) for k,w in methods.items()}
            moves.update(path="path",fork="fork",larger="path" if abs(u)>=abs(v) else "fork",
                         smaller="path" if abs(u)<=abs(v) else "fork",
                         prior=prior.get((d,u,v),"path" if abs(u)<=abs(v) else "fork"))
            for k,m in moves.items():
                counts[k]+=int(m==correct)
            rows.append(dict(prefix=[a,b,d,u,v],norms=[x,y],answer=correct,
                             moves="".join("1" if moves[k]=="path" else "0" for k in sorted(moves))))
        out[family]=dict(rows=rows,counts=counts)
    return out


def digest_inputs(root,seed):
    digest=sha256(seed.encode())
    base=Path(__file__).parent
    for name in ("law_trial","score_families","extend","laws","realize","interaction",
                 "distinguish","train_laws","edit_inputs"):
        digest.update((base/(name+".py")).read_bytes())
    for file in sorted(root.glob("*.json")):
        digest.update(file.read_bytes())
    return digest.hexdigest()


def evaluate(seed,root,out,resume=False,timings=None):
    token=digest_inputs(root,seed)
    out.mkdir(parents=True,exist_ok=resume)
    manifest=out/"inputs.json"
    if not manifest.exists():
        require(not list(out.iterdir()),"missing input manifest")
        write(manifest,dict(seed=seed,sha256=token,families=SIZES,policy=N_ORDER))
    require(read(manifest)["sha256"]==token,"different inputs or method. Use a fresh directory")
    if timings:
        timings.mkdir(exist_ok=resume,parents=True)
    totals=defaultdict(lambda:defaultdict(Counter))
    digests={}
    arms=options(root)
    for tag,family,task in panel(seed,root):
        path=out/(tag+".json.gz")
        if not path.exists():
            start=process_time()
            clock=perf_counter()
            results=run_case(task,arms)
            data=dict(tag=tag,task=task,results=results)
            # Atomic final name. An interrupted private write is never
            # used as a completed task on the next resume.
            tmp=out/("."+tag+".tmp")
            raw=(json.dumps(data,sort_keys=True,separators=(",",":"))+"\n").encode()
            with tmp.open("wb") as stream:
                with gzip.GzipFile(fileobj=stream,mode="wb",filename="",mtime=0) as z:
                    z.write(raw)
            tmp.replace(path)
            if timings:
                write(timings/(tag+".json"),dict(cpu=process_time()-start,elapsed=perf_counter()-clock))
        raw=gzip.decompress(path.read_bytes())
        record=json.loads(raw)
        require(record["tag"]==tag and record["task"]==task and set(record["results"])==set(arms),
                "incorrect task file")
        digests[tag]=sha256(raw).hexdigest()
        for key,x in record["results"].items():
            for scope in (family,"all"):
                totals[scope][key].update({field:int(x[field]) for field in ("labels","valid","at_eight","capped")})
        p=record["results"]["final"]
        print(tag,p["labels"],p["valid"],flush=True)
    path=out/"policy.json.gz"
    if not path.exists():
        start=process_time()
        clock=perf_counter()
        pack(path,orders(seed,root))
        if timings:
            write(timings/"policy.json",dict(cpu=process_time()-start,elapsed=perf_counter()-clock))
    raw=gzip.decompress(path.read_bytes())
    digests["policy"]=sha256(raw).hexdigest()
    policy=json.loads(raw)
    summary=dict(totals=totals,policy={k:v["counts"] for k,v in policy.items()},sha256=digests)
    if not (out/"summary.json").exists():
        write(out/"summary.json",summary)
    require(read(out/"summary.json")==summary,"different report")
    print("All results",dict(totals["all"]["final"]),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed",required=True)
    p.add_argument("--out",type=Path,default=Path("build/law-trial"))
    p.add_argument("--models",type=Path,default=Path("results/laws"))
    p.add_argument("--resume",action="store_true")
    p.add_argument("--timings",type=Path)
    opts=p.parse_args()
    evaluate(opts.seed,opts.models,opts.out,opts.resume,opts.timings)
