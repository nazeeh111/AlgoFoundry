"""Post-score diagnostics, quarantined from all training and controller choices.

Read a scored panel after all controllers have run. Enumerate the full
grammar and every tied weight on the combined training section. Replay
the 639 complete omission models, sharing identical weights only as a
computation optimization. No target outcome is used for training.
"""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
from time import process_time,perf_counter
import json
import runpy

import numpy as np

here=Path(__file__).parent
control=runpy.run_path(str(here/"field_panel.py"))
omissions=runpy.run_path(str(here/"omissions.py"))
source=runpy.run_path(str(here/"minimum_log.py"))
check,read,save,dot=(control[k] for k in ("check","read","save","dot"))


def digest(data):
    return sha256(source["raw"](data)).hexdigest()


def ties():
    tables,groups=source["load"](Path("results/minimum-log/retained.json"))
    xs,ys,mass,loss,known,_=source["FIVE"]["audit"]["dense"](groups)
    mask=loss==loss.min()
    check(int(loss.min())==215 and int(known[mask].min())==len(tables)==639,"uncertified source weights")
    cells=[[int(xs[i]),int(xs[i+1]),int(ys[j]),int(ys[j+1])] for i,j in zip(*np.nonzero(mask))]
    check(sum((b-a)*(d-c) for a,b,c,d in cells)==int(mass[mask].sum())==23439,"incorrect tie count")
    return dict(cells=cells,loss=215,pairs=23439)


def square(input_path):
    doc=read(input_path)
    points=sorted((x,y) for a,b,c,d in doc["cells"] for x in range(a,b) for y in range(c,d))
    check(len(set(points))==len(points)==23439 and points[0]==(702,11542),"different reference section")
    return np.asarray(points,dtype=np.int64).T


def histogram(data):
    return sorted(Counter(int(q) for q in data).items())


def leaves(case):
    """Enumerate in the original rational chart, without policy scores."""
    base,H,w,M,target,_,mean,_,_,steps,_=case.world
    costs={}
    coords=[None]*len(steps)
    cap=case.ref+case.budget
    rows=set()

    def walk(p,mu):
        j,ids,lift,*_=steps[len(p)]
        t=round(mu[j])
        if len(p)==case.h:
            coords[j]=t
            row=[case.C*b+dot(h,coords) for b,h in zip(base,H,strict=True)]
            check([dot(a,row) for a in M]==[v*case.C for v in target],"invalid integer formula")
            cost=dot(w,map(abs,row))
            check(cost>=case.ref,"impossible price")
            costs[p]=cost
            rows.add(tuple(coords))
            return
        for c,v in enumerate((t,t+(1 if mu[j]>=t else -1))):
            coords[j]=v
            child={a:mu[a]+lift[a]*(v-mu[j]) for a in ids}
            walk(p+(c,),child)

    walk((),mean)
    check(len(costs)==len(rows)==1<<case.h,"repeated grammar item")
    passes=sum(v<=cap for v in costs.values())
    best=min(costs.values())
    ix=min(p for p,v in costs.items() if v==best)
    return costs,dict(all=len(costs),feasible=passes,minimum=best,example="".join(map(str,ix)),
                      digest=digest(list(costs.values())))


def score_ties(case,weights,prices):
    """Propagate the live subset of optimal weight indices down the grammar."""
    xs,ys=weights
    cap=case.ref+case.budget
    out=np.full(len(xs),-1,dtype=np.int8)
    reached=set()

    def follow(p,indices,second):
        if not len(indices):
            return
        if len(p)<case.h:
            a=int(case.expand(p)[0][9])
            choice=(65535-xs[indices])*a+xs[indices]*1000000>0
            follow(p+(0,),indices[~choice],second)
            follow(p+(1,),indices[choice],second)
            return
        reached.add(p)
        failed=prices[p]>cap
        if second or not failed:
            out[indices]=int(second)+int(failed)
            return
        # Priority entries contain the sign for the chosen branch.
        rank=case.trial(p)["rank"]
        check(rank is not None,"changed first outcome")
        y=ys[indices]
        lines=np.asarray([(65535-y)*int(v[9])+y*int(v[5]) for v in rank])
        flips=lines.argmax(axis=0)
        for j,c in enumerate(p):
            follow(p[:j]+(1-c,),indices[flips==j],True)

    follow((),np.arange(len(xs)),False)
    check(int(out.min())>=0 and int(out.max())<=2,"tie uncovered")
    return out,len(reached)


def summary(arr):
    loss=arr[:,0]+arr[:,1]
    return dict(losses=histogram(loss),first_misses=histogram(arr[:,0]),
                both_missed=histogram(arr[:,1]),canonical=arr[0].tolist(),
                digest=digest(arr.tolist()))


def residual_weights():
    docs=read("results/intervention/comparisons.json")
    check(len(docs)==639,"restoration records")
    best=min(docs,key=lambda q:(q["restored"],q["index"]))
    check(best["index"]==162 and best["restored"]==202,"different historical comparison")
    omitted=omissions["models"](Path("results/omissions"))
    models=[q["model"] for q in omitted]
    check(models[167]==read("model/intervention.json"),"different intervention")
    return [read("model/correction.json"),best["update"]["chosen"],*models]


def replay(root,source_file,fixture=False):
    info=read(root/"run.json")
    keys=info["keys"]
    check(len(keys)==(24 if fixture else 432) and info["fixtures"]==fixture,"case count")
    if not fixture:
        audit=read(root/"audit.json")
        verdict=read(root/"summary.json")
        check(audit["cases"]==432 and audit["controllers"]==41 and
              len(verdict["subsets"]["all"]["arms"])==41,"score the complete panel first")
    models=residual_weights()
    ids=[omissions["identity"](w) for w in models]
    distinct=dict(zip(ids,models,strict=True))
    unique=list(distinct)
    index=[unique.index(key) for key in ids]
    weights=square(source_file)
    record=[]
    totals={}
    effects={}
    billed=Counter()
    split={}
    for j,key in enumerate(keys):
        row=read(root/"cases"/(key+".json"))
        ref=dict(row["reference"],spec=row["spec"])
        case=control["geometry"](ref)
        prices,ceiling=leaves(case)
        answers=score_ties(case,weights,prices)
        outcomes,names=answers
        def audit_trial(paths):
            check(all(prices[p]==case.trial(p)["cost"] for p in paths),"grammar disagreement")
            return int(prices[paths[0]]>case.ref+case.budget),int(prices[paths[-1]]>case.ref+case.budget)
        candidates=[case.run(w) for w in distinct.values()]
        results=np.array([audit_trial(r) for r in candidates],dtype=np.int32)
        repeated=results[index]
        for i,name in ((0,"trained"),(169,"intervention")):
            original=row["agents"][name]["trials"]
            check([z["path"] for z in original]==["".join(map(str,p)) for p in candidates[index[i]]],
                  "inconsistent panel "+name)
        for pos in sorted({0,len(outcomes)//2,len(outcomes)-1}):
            x,y=[int(a[pos]) for a in weights]
            u,v=control["axis"]("next"),control["axis"]("distance")
            w=dict(branch=[(65535-x)*a+x*b for a,b in zip(u["branch"],control["axis"]("intercept")["branch"])],
                   priority=[(65535-y)*a+y*b for a,b in zip(u["priority"],v["priority"])])
            check(sum(audit_trial(case.run(w)))==outcomes[pos],"error propagating tied models")
        chosen=row["agents"]["combined"]["trials"]
        check(sum(not r["success"] for r in chosen)==int(outcomes[0]),"canonical tie replay")
        family,*_,profile=key.split("-")
        for group in ("all",family,family+"-"+profile):
            if group not in totals:
                totals[group]=np.zeros((len(outcomes),2),np.int32)
                effects[group]=np.zeros_like(repeated)
                split[group]=Counter()
            totals[group][:,0]+=outcomes>0
            totals[group][:,1]+=outcomes>1
            effects[group]+=repeated
            split[group].update(cases=1,reachable=int(ceiling["feasible"]>0),
                  singleton=int(ceiling["feasible"]==1),all=ceiling["all"],valid=ceiling["feasible"])
        billed.update(grammar=len(prices),unique_models_played=len(candidates),
                     model_proposals=sum(map(len,candidates)),unshared_models=len(models),
                     unshared_proposals=len(models)+int(repeated[:,0].sum()),
                     tied_pairs=len(outcomes),tied_proposals=len(outcomes)+int((outcomes>0).sum()),
                     paths_reached_by_ties=names,features=len(case.prefixes),prices_in_policy_replay=len(case.outcomes))
        labels=[["".join(map(str,p)) for p in r] for r in candidates]
        record.append(dict(key=key,**ceiling,model_paths=labels,first=histogram(outcomes),
                    tied_digest=digest(outcomes.tolist()),distinct_by_ties=names))
        if (j+1)%24==0:
            print("Checked",j+1,"cases",flush=True)
    final={}
    for group,arr in effects.items():
        loss=arr.sum(axis=1)
        base=int(loss[0])
        final[group]=dict(ceiling=dict(split[group]),ties=summary(totals[group]),
                primary=arr[0].tolist(),restored=arr[1].tolist(),
                deletions=arr[2:].tolist(),deletion_histogram=histogram(loss[2:]),
                improved=int((loss[2:]<base).sum()),regressed=int((loss[2:]>base).sum()))
    return dict(groups=final,records=record,models=unique,indices=index,cost=dict(billed),ties=digest(weights.T.tolist()))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/fields"))
    p.add_argument("--weights",type=Path,default=Path("results/tied-source.json"))
    p.add_argument("--source-only",action="store_true")
    p.add_argument("--fixture",action="store_true")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path)
    args=p.parse_args()
    cpu,wall=process_time(),perf_counter()
    result=ties() if args.source_only else replay(args.root,args.weights,args.fixture)
    save(args.out,result)
    elapsed=dict(cpu=process_time()-cpu,wall=perf_counter()-wall)
    if args.timing:
        save(args.timing,elapsed)
    print(result.get("cost",len(result.get("cells",[]))),elapsed,flush=True)
