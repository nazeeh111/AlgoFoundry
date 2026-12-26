"""Read the field comparison without the training or controller implementations.

The language model's logged logits are a replay boundary. The reader
checks prompt construction, action selection and every submitted filter.
Recomputing those logits requires the separately pinned GGUF file.
"""
from argparse import ArgumentParser
from fractions import Fraction as F
from hashlib import sha256
from math import exp,factorial,isfinite,log1p,sqrt
from pathlib import Path
import json
import runpy

import numpy as np

HERE=Path(__file__).parent
phys=runpy.run_path(str(HERE/"fields.py"))
impl=runpy.run_path(str(HERE/"correction.py"))
marg=impl["marginal"]
check,read,dot,Replay=[impl[k] for k in ("check","read","dot","Replay")]
save=marg["save"]
NAMES=("residual","floor","phase-1","uniform-1","first-1","distance","quadratic",
       "inverse","absolute","next","half","next_phase","next_floor","sum_floor",
       "damped","damped_floor","damped_phase","opposite","intercept")
CONTROL=("random","portfolio","beam-next","beam-damped","knn")
PRIOR=("uniform","marginal","ridge","evolved")
FROZEN="7f4030143c1c477224c5434f8272c662a8b042079a0a584f0a27a1684fe2e1fa"


def digest(p):
    return sha256(Path(p).read_bytes()).hexdigest()


def axis(name):
    v=[int(k==name) for k in NAMES]
    return dict(branch=v,priority=v+[0]*8,scale=1)


def weights():
    base=Path("results/correction/fits")
    def load(folder,step=5):
        return read(base/folder/f"checkpoint-{step}.json")
    final=read("model/correction.json")
    start=axis("next")
    out=dict(trained=final,initial=start,intervention=read("model/intervention.json"))
    check(final==load("continuous")==load("continuous",4),"wrong deployed model")
    check(load("continuous",1)==load("continuous",2),"wrong early model")
    for j in (1,3):
        out[f"stage-{j}"]=load("continuous",j)
    for k in ("binary","blind","fixed","mixed","reverse","interleaved","reversed-order"):
        out[k]=load(k)
    for k in ("cycles","derivatives","surfaces"):
        out[k]=load(k,1)
    for k in ("calibrate","retune","combined"):
        out[k]=read(f"results/influence/full/{k}.json")["chosen"]
    for k in ("residual","quadratic","distance","inverse","next_phase","damped_floor","damped"):
        out[k]=axis(k)
    out["branch-only"]=dict(start,branch=final["branch"])
    out["retry-only"]=dict(start,priority=final["priority"])
    return out


def geometry(ref):
    system=phys["system"](ref["spec"])
    world=marg["start"](ref,system)
    doc=dict(ref,spec=dict(ref["spec"],size=len(system[-1])))
    return Replay(doc,world=world)


def estimate(doc):
    """Compute the volume directly in inactive response coordinates."""
    matrix,target,base,columns=phys["system"](doc["spec"])
    H=list(zip(*columns))
    rows=[H[i] for i in doc["inactive"]]
    transform=marg["old"]["inverse"](rows)
    volume=F(1,factorial(len(columns)))/abs(phys["basic"]["determinant"](rows))
    real=list(map(F,doc["row"]))
    slack=F(doc["real"])*F(doc["spec"]["tolerance"])
    for v in zip(*transform):
        lengths=[marg["old"]["ray"](real,[sign*dot(row,v) for row in H],
                    doc["spec"]["noise"],slack) for sign in (1,-1)]
        volume*=sum(lengths)
    d=0
    while d<80 and volume*(1<<(len(columns)*d))<1:
        d+=1
    return volume,d


def history(case,paths):
    results=[]
    for p in paths:
        val=case.trial(p)
        results.append(dict(path="".join(map(str,p)),coords=val["coords"],cost=val["cost"],
                            success=val["rank"] is None))
        if results[-1]["success"]:
            break
    return results


def model_prior():
    main=read("model/marginal.json")
    check(main["sha256"]==digest("model/marginal.safetensors"),"older checkpoint")
    check(main["weights"]=={k:v.tolist() for k,v in
          marg["load_file"]("model/marginal.safetensors").items()},"tensor mismatch")
    raw={"marginal":main["weights"],"evolved":read(
        "results/marginal-fit/evolve-101.json")["checkpoints"]["288"]}
    out={"ridge":np.array(read("results/marginal-controls.json")["weights"]["ridge-0.01"])}
    for k,terms in raw.items():
        mass=np.array(terms["mass"])
        p=np.exp(mass-mass.max())
        out[k]=(np.logaddexp(0.,np.array(terms["program"])),p/p.sum())
    return out


def probability(case,name,models,p):
    if name=="uniform":
        return .5
    signals,_,raw,_=case.expand(p)
    if name=="ridge":
        a,b=raw@models[name]
    else:
        tilt,steps,axes=case.world[8:]
        observation,_=marg["observe"](len(p),steps,*case.state[p],tilt,axes)
        rows=observation[0]
        A,m=models[name]
        extras=np.maximum(0.,rows[:,:,2:]@A-rows[:,:,:1])
        a,b=np.sum(rows[:,:,1]+extras@m,axis=1)
    margin=round(float(a-b),6)
    if not margin:
        return .5
    strength=float(a-b) if name=="ridge" else 16*(log1p(a)-log1p(b))
    z=max(.00001,min(14.,abs(strength)))
    return 1/(1+exp(z if margin<0 else -z))


def advanced(case,tag,log,models):
    method,prior=tag.split("-")
    table={}
    def lookup(p):
        if p not in table:
            table[p]=probability(case,prior,models,p)
        return table[p]
    def greedy(prefix):
        p=prefix
        while len(p)<case.h:
            a=lookup(p)
            digit=(round(1.4*a,12)>round(1.4*(1-a),12)) if method=="puct" else (a>.5)
            p+=(int(digit),)
        return p
    first=greedy(())
    result=[first]
    if case.trial(first)["rank"] is not None:
        if method=="puct":
            reward=1/(1+float(case.trial(first)["loss"]))
            for k,c in enumerate(first):
                if k==case.h-1:
                    break
                a=lookup(first[:k])
                scores=[round((reward if j==c else 0)+1.4*p*sqrt(2)/(1+int(j==c)),12)
                        for j,p in enumerate((1-a,a))]
                if int(scores[1]>scores[0])!=c:
                    break
        else:
            k=min(range(len(first)),key=lambda j:abs(lookup(first[:j])-.5))
        result.append(greedy(first[:k]+(1-first[k],)))
    expected=[["".join(map(str,p)),a] for p,a in sorted(table.items())]
    check(len(expected)==len(log["prior"]) and all(k==v and abs(a-b)<1e-8 for (k,a),(v,b)
          in zip(expected,log["prior"],strict=True)),"prior disagreement")
    return result


def nearest(case,log,mem):
    table={}
    def walk(prefix):
        p=prefix
        while len(p)<case.h:
            f=case.expand(p)[0]
            dist=np.sum(np.square(mem[:,:19]-f),axis=1)
            idx=np.lexsort((np.arange(len(mem)),dist))[:5]
            z=int(mem[idx,19].sum())
            table[p]=z,int(dist[idx[0]])
            p+=(int(z>0),)
        return p
    a=walk(())
    choices=[a]
    if case.trial(a)["rank"] is not None:
        j=min(range(len(a)),key=lambda i:abs(table[a[:i]][0]))
        choices.append(walk(a[:j]+(1-a[j],)))
    check(log["neighbors"]==[["".join(map(str,p)),*v] for p,v in sorted(table.items())],
          "neighbor lookup")
    return choices


def beam(case,tag):
    col=9 if tag=="beam-next" else 14
    candidates=[()]
    for j in range(case.h):
        costs={p+(d,):case.expand(p)[3][d][col] for p in candidates for d in range(2)}
        candidates=sorted(costs,key=lambda q:(costs[q],q))[:2]
    return candidates


def replay(case,name,log,models,mem,seed,key,policies):
    if name in policies:
        paths=case.run(policies[name])
    elif name=="knn":
        paths=nearest(case,log,mem)
    elif name.startswith("beam-"):
        paths=beam(case,name)
    elif name=="random":
        code=sha256(f"{seed}/{key}/random".encode()).hexdigest()
        u=int(code[:32],16)%(2**case.h)
        v=int(code[32:],16)%(2**case.h-1)
        paths=[tuple((n>>j)&1 for j in reversed(range(case.h))) for n in (u,v+int(v>=u))]
    elif name=="portfolio":
        paths=[case.run(axis(tag))[0] for tag in ("next","inverse")]
    else:
        paths=advanced(case,name,log,models)
    expect=history(case,paths)
    check(log["trials"]==expect,"wrong trajectory "+key+"/"+name)
    work(case,log,name.startswith("beam-"))


def work(case,log,wide=False):
    paths=[r["path"] for r in log["trials"]]
    visited=len({p[:j] for p in paths for j in range(case.h)})
    check(0<len(paths)<=2 and visited<=2*case.h-1 and len(set(paths))==log["distinct"]
          and log["prefixes"]==(2*case.h-1 if wide else visited)
          and log["calls"]>=log["prefixes"],"cost report")


def unknown(record,ref,policies):
    volume,d=estimate(ref)
    proto=geometry(dict(ref,bits=d))
    check(set(record["unknown"])=={"ascending","volume","trained","initial","intervention"},
          "missing precision solver")
    count=0
    for name,run in record["unknown"].items():
        steps=run["work"]["continuous"]
        check(run["status"] in ("success","cap","precision") and 0<=steps<=20000,"search status")
        if run["status"]=="cap":
            check(steps==20000,"incorrect cap")
        if run["status"]=="success":
            count+=1
            check(phys["verify"](dict(ref,x=run["numerator"]))==run["nodes_below"],"wrong proof")
        if name=="ascending":
            continue
        check(F(run["volume"])==volume and d==run["guess"],"wrong volume")
        if name=="volume":
            check(run["attempts"]==[] and not run["nodes"] and not run["from_policy"],"extra trials")
            continue
        tried=proto.run(policies[name])
        check(len(tried)==len(run["attempts"]),"unrecorded attempt")
        for path,event in zip(tried,run["attempts"],strict=True):
            value=proto.trial(path)
            check(event==dict(path=list(path),cost=value["cost"],coords=value["coords"],
                  success=value["rank"] is None,excess=str(value["loss"])),"unverified forecast trial")
        check(run["nodes"]==len({p[:j] for p in tried for j in range(proto.h)}),"forecast prefixes")
        used=run["status"]=="success" and d==ref["bits"] and proto.trial(tried[-1])["rank"] is None
        check(used==run["from_policy"] and (not used or proto.trial(tried[-1])["row"]==run["numerator"]),
              "incorrect source attribution")
    return count


GUIDANCE={
    "branch":("I am choosing between two ways to round a filter coefficient. "
        "I need the lower final noise. Each option has three costs, in order: "
        "forecast noise (most important), current noise, and rounding energy. "
        "Lower is better. The costs are on a 0 to 100 scale.\n"),
    "repair":("A rounded filter failed its noise limit. I can keep a decision or reverse it. "
        "I need the lower final noise. Each option has three costs, in order: "
        "estimated noise halfway to the change (most important), uphill slope, "
        "and original forecast noise. Lower is better. The costs are on a 0 to 100 scale.\n")
}


def frozen_margin(row,event,kind):
    ids=(9,0,6) if kind=="branch" else (23,24,9)
    v=[min(100,max(0,round(50+int(row[j])*48/1e6))) for j in ids]
    a=", ".join(map(str,v))
    b=", ".join(str(100-u) for u in v)
    prompt="\n".join(GUIDANCE[kind]+"Option 0 costs "+x+". Option 1 costs "+y+
                   ". The lower cost option is option " for x,y in ((a,b),(b,a)))
    check(sha256(prompt.encode()).hexdigest()==event["sha256"],"prompt mismatch")
    (l,r),(u,w)=event["logits"]
    check(all(isfinite(z) for z in (l,r,u,w)) and len(event["tokens"])==2 and
          all(type(n) is int and n>=1 for n in event["tokens"]),"digit log")
    gap=round((r-l)-(w-u),5)
    check(gap==event["margin"] and (a!=b or not gap),"incorrect antisymmetrized score")
    return gap


def check_frozen(case,log):
    records=iter(log["branch"])
    def follow(p):
        while len(p)<case.h:
            event=next(records,None)
            check(event is not None and event["prefix"]=="".join(map(str,p)),"wrong language model step")
            p+=(int(frozen_margin(case.expand(p)[0],event,"branch")>0),)
        return p
    first=follow(())
    trial=case.trial(first)
    paths=[first]
    if trial["rank"] is None:
        check(not log["repair"] and log["flip"] is None,"repair after success")
    else:
        scores=[frozen_margin(v,w,"repair") for v,w in zip(trial["rank"],log["repair"],strict=True)]
        j=scores.index(max(scores))
        check(j==log["flip"],"wrong reversal")
        paths.append(follow(first[:j]+(1-first[j],)))
    check(next(records,None) is None and history(case,paths)==log["trials"],"wrong language model path")
    work(case,log)
    return len(log["branch"])+len(log["repair"])


def keys(tiny):
    for f in ("heat","aperture"):
        for i in range(2 if tiny else 6):
            for m in ((2,3) if tiny else range(4,10)):
                for shot in range(1 if tiny else 2):
                    for c in ("uniform","unequal","shift"):
                        yield f"{f}-{i}-{m}-{shot}-{c}"


def run(root,seed,with_qwen=True):
    info=read(root/"run.json")
    small=seed=="fixtures"
    names=list(keys(small))
    check(info["seed"]==seed and info["fixtures"]==small and info["keys"]==names and
          info["cap"]==20000 and info["proposals"]==2 and info["batch"]==12 and
          info["frozen"]==FROZEN,"panel header")
    for path,h in info["files"].items():
        file=Path(path)
        check(not file.is_absolute() and file.parts[0] in ("algofoundry","bench","verification",
             "model","results") and ".." not in file.parts and file.suffix in (".py",".json",".safetensors")
             and digest(file)==h,"panel file mismatch")
    check({p.stem for p in (root/"cases").glob("*.json")}==set(names),"case coverage")
    weights_by_name=weights()
    labels=set(weights_by_name)|set(CONTROL)|{m+"-"+k for m in ("puct","discrepancy") for k in PRIOR}
    check(set(info["agents"])==labels and len(info["agents"])==len(labels)==40,"agent list")
    models=model_prior()
    mem=np.asarray(read("results/field-memory.json"),dtype=np.int64)
    check(mem.shape==(1423,20) and abs(mem).max()<=1000000,"memory shape")
    frozen={}
    if with_qwen:
        for i in range(0,len(names),12):
            batch=read(root/"frozen"/f"{i//12:03}.json")
            check(set(batch)==set(names[i:i+12]),"mixed batch")
            frozen.update(batch)
    counted=attempts=exact=queries=0
    unique=set()
    for i,key in enumerate(names):
        record=read(root/"cases"/(key+".json"))
        spec=phys["regenerate"](seed,key,small)
        check(key==record["key"] and spec==record["spec"],"wrong generated instrument")
        check(record["status"]=="success","incomplete evaluation")
        unique.add(json.dumps(spec,sort_keys=True))
        ref=dict(record["reference"],spec=spec)
        check(set(record["agents"])==labels,"missing agent")
        exact+=unknown(record,ref,weights_by_name)
        case=geometry(ref)
        check([t[0] for t in case.world[-2]]==record["order"],"pivot sequence")
        for name,log in record["agents"].items():
            replay(case,name,log,models,mem,seed,key,weights_by_name)
            attempts+=len(log["trials"])
        if with_qwen:
            queries+=2*check_frozen(case,frozen[key])
            attempts+=len(frozen[key]["trials"])
        counted+=len(case.outcomes)
        if (i+1)%24==0:
            print(i+1,"checked",flush=True)
    check(len(unique)==len(names),"duplicate specifications")
    return dict(cases=len(names),controllers=len(labels)+int(with_qwen),trials=attempts,
                distinct=counted,exact_proofs=exact,language_prompts=queries)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--seed",required=True)
    p.add_argument("--without-qwen",action="store_true")
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    report=run(args.root,args.seed,not args.without_qwen)
    if args.out:
        save(args.out,report)
    print(report,flush=True)
