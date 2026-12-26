"""Verify the retrospective restored fit for all 639 omission directions.

The source for an alternative is the archived model at the end of its
omission run. Check its decisions on the whole source, reconstruct the
restored fit from the original log, and account for coincident proposals.
Full omission training can be repeated separately with check-omissions.sh.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction
from math import comb
from pathlib import Path
import runpy

review=runpy.run_path(str(Path(__file__).with_name("retraining.py")))
omitted=review["omitted"]
read,check,Replay,save=(review[x] for x in ("read","check","Replay","save"))
ROOT=Path("results/intervention")


def background():
    refs=read("results/correction/references.json")
    keys=[r["key"] for r in refs]
    check(len(keys)==len(set(keys))==639,"population")
    cases=[Replay(r["proof"]) for r in refs]
    lookup={k:i for i,k in enumerate(keys)}
    original=[{} for _ in cases]
    for k in range(1,6):
        steps=read(f"results/correction/fits/continuous/stage-{k}.json")["updates"]
        for item in steps:
            for key,rows in item["new"].items():
                i=lookup[key]
                for entry in rows:
                    p=review["audit"]["trace"](cases[i],entry)
                    check(p not in original[i],"repeated measurement")
                    original[i][p]=None
            check(sum(map(len,original))==item["measure"]["measured"],"baseline log")
    section=(steps[-2]["chosen"],steps[-1]["proposed"],steps[-1]["certificate"])
    base=read("model/correction.json")
    loss=section[2]["loss"]
    check(base==steps[-1]["chosen"] and review["tally"](cases,base)["loss"]==loss,"unexpected base")
    return cases,keys,original,section,base,loss


def distribution(series,loss):
    # Sort once. An element at position i wins exactly when it is included
    # together with two strictly later positions under deterministic ties.
    total=comb(len(series),3)
    counts=Counter()
    for i,v in enumerate(sorted(series)[:-2]):
        counts[min(loss,v)]+=comb(len(series)-i-1,2)
    low=min(series)
    mu=Fraction(sum(n*v for v,n in counts.items()),total)
    return dict(best=low,winners=[i for i,v in enumerate(series) if v==low],
                frequencies={str(k):n for k,n in Counter(series).items()},
                random=dict(mean=str(mu),count=total,minima={str(k):n for k,n in counts.items()}))


def verify(root):
    cases,keys,original,section,base,loss=background()
    rows=omitted["models"](Path("results/omissions"))
    info=read(root/"contacts.json")
    diagnostic=review["check_contacts"](cases,original,section,info["scores"],info["extra"])
    chosen=[i for i,s in enumerate(info["scores"]) if s["gap"]>0]
    check(chosen==info["selected"] and len(chosen)==3 and info["loss"]==loss,"selection rule")
    print("Checked source and deletion scores",chosen,flush=True)
    effects=read(root/"comparisons.json")
    check([effects[i] for i in chosen]==read(root/"proposals.json"),"intervention transcript")
    cache={}
    union=[set(b) for b in original]
    for k,items in info["extra"]["new"].items():
        union[int(k)].update(tuple(map(int,r["path"])) for r in items)
    for i,(d,record) in enumerate(zip(rows,effects,strict=True)):
        check(record["index"]==i and keys[i]==d["key"]==record["task"],"index mismatch")
        w=d["model"]
        removed=omitted["trial"](cases[i],w)
        charge=d["history"][-1]["evaluations"]+len(removed)
        check(removed==d["prediction"] and charge==record["selection_cost"],"deletion trial")
        direct=d["history"][-1]["turns"][-1][2]+sum(not r["success"] for r in removed)
        tag=omitted["identity"](w)
        fit=record["update"]
        if tag not in cache:
            end,fresh=review["recheck"](cases,original,base,w,fit)
            a=review["tally"](cases,w)
            b=review["tally"](cases,end)
            check(b["loss"]<=min(a["loss"],loss),"lost a feasible endpoint")
            cache[tag]=(fit,fresh,a["loss"],b["loss"])
        same,n,first,second=cache[tag]
        check(same==fit and first==direct==record["direct"] and n==record["fresh"]
              and second==record["restored"],"wrong costs")
        for k,items in fit["new"].items():
            union[int(k)].update(tuple(map(int,r["path"])) for r in items)
        if (i+1)%100==0:
            print("Verified",i+1,"of",len(rows),flush=True)
    direct,restored=([e[k] for e in effects] for k in ("direct","restored"))
    summary=dict(subset=chosen,baseline=loss,direct=distribution(direct,loss),
                 restored=distribution(restored,loss),fresh=sum(e["fresh"] for e in effects),
                 unique_evaluations=sum(map(len,union)))
    check(summary==read(root/"summary.json"),"retrospective summary")
    best=min(chosen,key=lambda i:restored[i])
    check(restored[best]<loss,"incumbent tie")
    model=effects[best]["update"]["chosen"]
    check(model==read("model/intervention.json")==read(root/"weights.json"),"unexpected published model")
    def billed(seq):
        return dict(selection=sum(effects[i]["selection_cost"] for i in seq),
                    fresh=sum(effects[i]["fresh"] for i in seq))
    return dict(benchmark=review["tally"](cases,base),base_trials=sum(map(len,original)),
                diagnostic=diagnostic,selected=billed(chosen),all=billed(range(len(effects))),
                improved_direct=sum(t<loss for t in direct),
                improved_restored=sum(t<loss for t in restored),
                new_gains=sum(t<loss<=v for t,v in zip(restored,direct,strict=True)),
                models=len(cache),chosen=best,model=review["tally"](cases,model),
                sha256=omitted["digest"]("model/intervention.json"),**summary)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    result=verify(args.root)
    print(result)
    if args.out:
        save(args.out,result)
