"""Refit the same 414 weights with one alternative input. Reuse all terminal rewards."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from time import process_time,perf_counter
import argparse
import numpy as np
from safetensors.numpy import save as pack,load as unpack

from .round_model import FEATURES,encode,decode
from .round_joint import adjugate,change_flags
from .rounding import frame
from .round_space import exchange
from .scan import check
from .scan_search import read,save
from .train_round import load_sets,materialize,learn,identity,SEEDS,DEFAULT_STEPS

INPUTS=FEATURES[:7]+("changes_when_last",)+FEATURES[8:]
METHODS=("joint","blank","shuffled")


def relabel(graph,base,precision):
    """Reconstruct states only at existing choices, without any terminal evaluation.

    Two different choices cannot contract to the same nonterminal
    child. A surviving common descendant of every choice would have
    to fix every current free coordinate. Thus there are no skipped
    state transitions along edges to surviving nonterminal nodes.
    """
    states={graph.root:base.at_gain(graph.gain)}
    h=sha256()
    counts=Counter()
    for width,layer in sorted(graph.levels.items(),reverse=True):
        for code,x,nexts in layer:
            f=states.pop(code)
            check(width==len(f.labels) and [r[7] for r in x]==[i/8 for i in f.labels],
                  "different feature order")
            flags=change_flags(f,precision)
            counts.update(states=1,flags=sum(flags),arcs=width,changes=int(0<sum(flags)<width))
            h.update(f"{code}/".encode()+bytes(flags))
            for j,(row,child,flag) in enumerate(zip(x,nexts,flags,strict=True)):
                row[7]=float(flag)
                if child>=0:
                    _,nxt=f.take(j)
                    if child in states:
                        check(states[child]==nxt,"inconsistent conditional state")
                    else:
                        states[child]=nxt
    check(not states and counts["states"]==graph.size and counts["arcs"]==graph.arcs,
          "missing decision")
    return dict(**counts,digest=h.hexdigest())


def remap(groups):
    log=[]
    for stage,bank in enumerate(groups):
        for j,batch in enumerate(bank):
            chart=None
            for g in batch:
                if chart!=g.spec:
                    chart=g.spec
                    base=frame(exchange(chart))
                    prec=adjugate(base.cov)
                row=relabel(g,base,prec)
                log.append(dict(stage=stage,batch=j,gain=g.gain,**row))
            print("replay",stage,j,len(log),flush=True)
    return log


def configure(batches,pristine,mode,seed):
    for key,b in batches.items():
        old=pristine[key]
        x=b.x[:,7]
        if mode=="blank":
            x.fill(0.)
        else:
            x[:]=old
        if mode=="shuffled":
            rng=np.random.default_rng(identity(f"flag/{seed}/{key}"))
            for layer in b.layers:
                # Independent across states, fixed over optimizer iterations.
                q=x[layer.arcs].reshape(layer.children.shape)
                order=np.argsort(rng.random(q.shape),axis=1,kind="stable")
                q[:]=np.take_along_axis(q,order,axis=1)
            check(x.sum()==old.sum(),"different total flag count")


def export(out,model):
    w=read(out/"joint-101.json")["checkpoints"][str(DEFAULT_STEPS*3)]
    raw=pack(decode(w))
    check(encode(unpack(raw))==w,"weight export")
    model.mkdir(exist_ok=True,parents=True)
    f=model/"round-joint.safetensors"
    if f.exists():
        check(f.read_bytes()==raw,"different deployed update")
    else:
        with f.open("xb") as handle:
            handle.write(raw)
    save(model/"round-joint.json",dict(features=INPUTS,weights=w,seed=101,updates=DEFAULT_STEPS*3,
                                    sha256=sha256(raw).hexdigest()))


def run(src,cache,number,out,cost,model,resume):
    start,when=process_time(),perf_counter()
    groups,records=load_sets(src,cache,number)
    files={p:sha256(Path(p).read_bytes()).hexdigest()
           for p in ("algofoundry/train_joint.py","algofoundry/round_joint.py",
                     "algofoundry/train_round.py","algofoundry/round_model.py")}
    info=dict(files=files,records=records,inputs=INPUTS,number=number,methods=METHODS,
              seeds=SEEDS,steps=DEFAULT_STEPS)
    out.mkdir(exist_ok=resume,parents=True)
    if cost:
        cost.mkdir(exist_ok=resume,parents=True)
    save(out/"inputs.json",info)
    log=remap(groups)
    save(out/"flags.json",log)
    batches=materialize(groups,"learn",None)
    # Release the Python lists before performing the 15 fits.
    del groups
    pristine={key:b.x[:,7].copy() for key,b in batches.items()}
    if cost and not (cost/"setup.json").exists():
        save(cost/"setup.json",dict(cpu=process_time()-start,elapsed=perf_counter()-when))
    for mode in METHODS:
        for seed in SEEDS:
            file=f"{mode}-{seed}.json"
            if resume and (out/file).exists() and (not cost or (cost/file).exists()):
                prior=read(out/file)
                check(prior["input"]==mode and prior["seed"]==seed,"resume record")
                continue
            start,when=process_time(),perf_counter()
            configure(batches,pristine,mode,seed)
            history=learn(batches,"learn",seed)
            history["input"]=mode
            save(out/file,history)
            price=dict(cpu=process_time()-start,elapsed=perf_counter()-when)
            if cost and not (cost/file).exists():
                save(cost/file,price)
            print(mode,seed,history["actions"],round(price["cpu"],4),flush=True)
    if model:
        export(out,model)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--src",type=Path,required=True)
    p.add_argument("--cache",type=Path,required=True)
    p.add_argument("--number",type=int,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cost",type=Path)
    p.add_argument("--model",type=Path)
    p.add_argument("--resume",action="store_true")
    run(**vars(p.parse_args()))
