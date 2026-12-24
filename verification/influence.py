"""Audit the short log by materializing the complete common subdivision.

The learner never builds the subdivision. This intentionally slower check
reconstructs every used integer row, then handles every individual deletion
by copying the summed cost surface and directly subtracting the case.
"""
from argparse import ArgumentParser
from fractions import Fraction
from pathlib import Path
from hashlib import sha256
import json
import runpy

import numpy as np

helper=runpy.run_path(str(Path(__file__).with_name("correction.py")))
TOP,Replay,boxes,read,check=(helper[k] for k in ("TOP","Replay","boxes","read","check"))


# Bind the experiment order and each exact cutoff, not only its count.
LOGS = {
    "bias": ("2fc12095c131f8d70c7477e9cea046f52346c7f53e47f7401a8e18176fb30f71",
              "8b9320545aaba3975c03dd50182a0e69bdc48c1635be0513db6731d27f1c3274"),
    "calibrate": ("865c8358c0e73f9caef406c8cdcf6786f6d15922214474b864f7fc110df84087",
                   "f8afd8d61a6579ca891e2aa7ec18532d5bb71c512130cb05162d0b7e271c3c28"),
    "combined": ("07ce0e91c3c1c7ef6c5cb7ab6085f3dfc60458e7229fd1c85f9f22bf2aa87d47",
                  "869478029546b311dd1d72a4087b76341a0e5e1e52c04c8a144f0f61490b77d3"),
    "retune": ("f12e4b8b872e1d68840f2289e694ec1ca4a7ecc845b51d358f52451b2a0fd739",
                "299c25d623de047d7b32277136a0f02b3f6e50843a76ae89ebebcb82af3c5808"),
    "shape": ("c85a855d7e2614908a59c010c2309327c4ee887cb3637b1b03c09e624a8ccd4f",
               "d0a4fe811f91c81d9b82c09ec92d56d17181f35eecbbdfcee1f507e30b62879d"),
}


def bind(root,short):
    paths=(root/short.name,short)
    check(tuple(sha256(p.read_bytes()).hexdigest() for p in paths)==LOGS.get(short.stem),
          "different logged experiment")


def dense(groups):
    xs,ys = {0,TOP+1},{0,TOP+1}
    for g in groups:
        for x,z,y,w,_,_ in g:
            xs.update((x,z+1))
            ys.update((y,w+1))
    x,y = map(sorted,(xs,ys))
    xloc,yloc = ({t:j for j,t in enumerate(axis)} for axis in (x,y))
    weight = np.diff(x)[:,None]*np.diff(y)[None,:]
    loss = np.zeros(weight.shape,dtype=np.int16)
    known = np.zeros_like(loss)
    sections = []
    for g in groups:
        col=[]
        for l,u,a,b,z,t in g:
            key = np.s_[xloc[l]:xloc[u+1],yloc[a]:yloc[b+1]]
            if z:
                loss[key] += z
                col.append(key)
            if t:
                known[key] += t
        sections.append(col)
    check(weight.sum()==(TOP+1)**2 and known.max()<=len(groups),"grid partition")
    return x,y,weight,loss,known,sections


def trace(case,entry):
    p=tuple(map(int,entry["path"]))
    item=case.trial(p)
    check((entry["cost"],entry["coords"])==(item["cost"],item["coords"]),"invalid experiment")
    return p


def correct(groups,records):
    x,y,weight,loss,known,sections = dense(groups)
    n = len(sections)
    if records is not None:
        check(len(records)==n+1,"case count")
    actual = None
    gaps = disruptions = None
    expected = []
    result = []
    for i in range(n+1):
        own = np.zeros_like(loss)
        if i:
            for key in sections[i-1]:
                own[key]+=1
        check(own.max()<=2,"invalid failure count")
        total = loss-own
        best = int(total.min())
        opt = (total==best)
        check(known[opt].min()==n,"a tied result uses an unknown experiment")
        hi,hj = divmod(int(opt.argmax()),len(y)-1)
        choice = [x[hi],y[hj]]
        histogram = [int(weight[opt & (own==j)].sum()) for j in range(3)]
        omitted = int(own[hi,hj]) if i else None
        checked = dict(loss=best,chosen=choice,counts=histogram,omitted_loss=omitted,
                       unresolved=None)
        if records is not None:
            check(checked=={key:records[i][key] for key in checked},"incorrect deletion fit "+str(i))
        result.append(checked)
        if not i:
            actual=opt
            baseline=best
            gaps=np.zeros(np.count_nonzero(opt),np.int64)
            disruptions=np.zeros_like(gaps)
        else:
            excess = total[actual]-best
            gaps+=excess
            disruptions+=(excess>0)
            expected.append(baseline-best)
    check(int(gaps.min())==int(gaps.max())==sum(expected)-baseline,"variable total gap")
    width=weight[actual]
    keys=np.flatnonzero(actual)
    first=int(keys[disruptions.argmin()])
    i,j=divmod(first,loss.shape[1])
    levels=[{k:t for k,t in enumerate(r["counts"]) if t} for r in result[1:]]
    mean=sum(Fraction(sum(k*t for k,t in r.items()),sum(r.values())) for r in levels)
    report=dict(loss=baseline,optima=int(width.sum()),total_gap=int(gaps[0]),
        marginal_counts=[expected.count(k) for k in range(3)],
        disrupted=dict(least=int(disruptions.min()),most=int(disruptions.max()),chosen=int(disruptions[0]),
           mean=str(Fraction(int(width@disruptions),int(width.sum()))),least_at=[x[i],y[j]]),
        omitted=dict(least=sum(map(min,levels)),most=sum(map(max,levels)),mean=str(mean),
                     chosen=sum(r["omitted_loss"] for r in result[1:])),
        different=sum(r["chosen"]!=result[0]["chosen"] for r in result[1:]),
        unstable_ties=sum(len(h)>1 for h in levels))
    if records is None:
        return report,loss.shape,result
    return report,loss.shape


def audit(sources,meta,short):
    ids=meta["source"]
    n=len(ids)
    sizes=short["first"]
    logs=short["traces"]
    check(n==len(logs)==len(sizes)==len(set(ids)),"log size")
    histories=[]
    for name,size,entries in zip(ids,sizes,logs):
        p=[trace(sources[name],e) for e in entries]
        check(1<=size<=len(p)==len(set(p)),"non-distinct trials")
        histories.append(p)
    full_count=sum(map(len,histories))
    check(sum(sizes)==meta["methods"]["capped"]["learning"]["measured"],"training count")
    check(full_count==short["totals"]["measured"] and
          full_count-sum(sizes)==sum(v["fresh"] for v in short["steps"]),"additional outcomes")
    def fields(closed):
        return [list(boxes(sources[k],p if closed else p[:m],meta["start"],meta["end"]))
                for k,p,m in zip(ids,histories,sizes,strict=True)]
    before=fields(False)
    after=fields(True)
    root=meta["records"][0]
    x,y,width,loss,known,_=dense(before)
    active=loss==loss.min()
    i,j=divmod(int(active.argmax()),len(y)-1)
    check(int(known[active].min())==n and int(width[active].sum())==root["counts"][0] and
          root["loss"]==int(loss.min()) and root["chosen"]==[x[i],y[j]],"full fit")
    report,shape=correct(after,meta["records"])
    check(report==meta["summary"],"instability summary")
    return dict(cases=n,initial=sum(sizes),after=full_count,rectangles=sum(map(len,after)),
                partition=shape,fit_loss=report["loss"],gaps=report["total_gap"])


def run(root,reference,short,out):
    raw=read(reference)
    cache={}
    reports={}
    for file in sorted(short.glob("*.json")):
        bind(root,file)
        name=file.stem
        meta=read(root/(name+".json"))
        for k in meta["source"]:
            if k not in cache:
                proof=next(z["proof"] for z in raw if z["key"]==k)
                cache[k]=Replay(proof)
        reports[name]=audit(cache,meta,read(file))
        print(name,reports[name],flush=True)
    check(set(reports)=={"bias","calibrate","combined","retune","shape"},"study arms")
    if out:
        with out.open("x") as fp:
            json.dump(reports,fp,sort_keys=True,separators=(",",":"))
            fp.write("\n")


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--reference",type=Path,default=Path("results/correction/references.json"))
    p.add_argument("--short",type=Path,required=True)
    p.add_argument("--out",type=Path)
    run(**vars(p.parse_args()))
