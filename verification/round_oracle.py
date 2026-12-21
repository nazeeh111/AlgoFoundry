"""How many orders of centroid rounding can succeed at the true minimum?

This retrospective calculation is deliberately outside the search budget.
It uses only the reference proof to reconstruct the conditional geometry.
A node is the set of integer assignments already made. Conditioning commutes
once these assignments have been fixed, even when rounding decisions do not.
"""
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from math import factorial
from pathlib import Path
import argparse
import json
import runpy
from time import perf_counter,process_time

audit=runpy.run_path(str(Path(__file__).with_name("round_replay.py")))
check,read,save,dot,shrink=(audit[k] for k in ("check","read","save","dot","shrink"))


def measure(doc,tree=None):
    audit["verify"](doc)
    top,sites,goal,basis,signal=audit["chart"](doc) if tree is None else tree
    size=doc["spec"]["size"]
    weights=doc["spec"]["noise"] or [1]*len(sites)
    C=1<<doc["bits"]
    cap=F(doc["real"])*(1+F(doc["spec"]["tolerance"]))*C
    states={}
    outcomes={}
    edge_count=0

    def walk(values,labels,u,d,V):
        # Each covariance may be multiplied by a state-specific positive
        # constant. The ratio V[i,j]/V[j,j] is unchanged.
        nonlocal edge_count
        if values in states:
            return states[values]
        if not labels:
            x=[C*z+dot(v,values) for z,v in zip(basis,signal)]
            audit["proof"]["legal"](x,sites,goal,C)
            cost=dot(weights,map(abs,x))
            outcomes[values]=cost
            result=int(cost<=cap),cost,(),cost,()
        else:
            hits=0
            best=worst=None
            for j,label in enumerate(labels):
                edge_count+=1
                rounded=round(F(u[j],d))
                target=values[:label]+(rounded,)+values[label+1:]
                rest=labels[:j]+labels[j+1:]
                if target not in states:
                    other=[k for k in range(len(labels)) if k!=j]
                    diag=V[j][j]
                    delta=d*rounded-u[j]
                    mean,den=shrink([u[k]*diag+V[k][j]*delta for k in other],d*diag)
                    flat,_=shrink([V[h][k]*diag-V[h][j]*V[j][k] for h in other for k in other],0 if other else 1)
                    r=len(rest)
                    cov=[flat[i*r:i*r+r] for i in range(r)]
                    walk(target,rest,mean,den,cov)
                good,v,lo,w,hi=states[target]
                hits+=good
                if best is None or v<best[0]:
                    best=v,(label,)+lo
                if worst is None or w>worst[0]:
                    worst=w,(label,)+hi
            result=(hits,*best,*worst)
        states[values]=result
        return result

    good,lo,first,hi,last=walk((None,)*size,tuple(top.labels),top.u,top.d,top.M)
    count=factorial(size)
    check((good>0)==(lo<=cap) and (good==count)==(hi<=cap),"order totals")
    # Check the extremal paths against unrecombined sequential conditioning.
    def witness(order,cost):
        node=top
        row=[0]*size
        for label in order:
            j=node.labels.index(label)
            row[label]=node.result[j]
            if len(node.labels)>1:
                node=node.take(j)
        check(outcomes[tuple(row)]==cost,"extreme order")
        return dict(order=order,coords=row,cost=cost)
    return dict(valid=good,orders=count,states=len(states),edges=edge_count,
                unique=len(outcomes),unique_valid=sum(v<=cap for v in outcomes.values()),
                best=witness(first,lo),worst=witness(last,hi)),outcomes


def case(record,search=None,models=None,seed=None):
    doc=record["threshold"]["proof"]
    if doc is None:
        return dict(unresolved=True)
    tree=audit["chart"](doc)
    tally,costs=measure(doc,tree)
    if search is not None:
        tally["tree_decisions"]=paths["replay"](record["key"],doc,tree[0],search["rows"],seed,models)
        for row in search["rows"].values():
            for trial in row["history"]:
                check(costs[tuple(trial["coords"])]==trial["cost"],"unreachable agent proposal")
    centered=0
    alternate=0
    off=0
    for key,row in record["methods"].items():
        if key in audit["DIRECT"] or key in audit["RAW"]:
            alternate+=row["success"]
            off+=int(row["success"] and tuple(row["coords"]) not in costs)
        else:
            check(costs[tuple(row["coords"])]==row["cost"],"unreachable centered proposal")
            centered+=row["success"]
    tally.update(centered=centered,alternate=alternate,off=off)
    return tally


def totals(records):
    result=Counter()
    rates=F(0)
    for r in records:
        if r.get("unresolved"):
            result["unresolved"]+=1
            continue
        result.update({k:r[k] for k in ("valid","orders","states","edges","unique","unique_valid")})
        rates+=F(r["valid"],r["orders"])
        result["resolved"]+=1
        result["none" if not r["valid"] else "all" if r["valid"]==r["orders"] else "mixed"]+=1
        result["any_centered"]+=bool(r["centered"])
        result["missed"]+=bool(r["valid"] and not r["centered"])
        result["only_alternate"]+=bool(not r["centered"] and r["alternate"])
        result["impossible_but_alternate"]+=bool(not r["valid"] and r["alternate"])
        result["off_class_success"]+=bool(r["off"])
    return dict(result,expected=str(rates))


paths=runpy.run_path(str(Path(__file__).with_name("round_paths.py")))


def run(folder,seed,out,cost,search,root):
    start=process_time(),perf_counter()
    manifest=read(folder/"inputs.json")
    check(seed==manifest["seed"] and not manifest["fixture"],"wrong panel")
    data={}
    models=audit["policies"](root)
    for name,spec in audit["cases"](seed):
        item=read(folder/(name+".json"))
        check(item["key"]==name and spec==item["spec"],"changed case")
        agent=read(search/(name+".json"))
        check(agent["key"]==name and agent["ref"]==audit["digest"](folder/(name+".json")),"agent record")
        data[name]=case(item,agent,models,seed)
        if len(data)%30==0:
            print(len(data),totals(data.values()),flush=True)
    check(list(data)==manifest["cases"],"wrong case list")
    result=dict(seed=seed,records=data,tree_decisions=sum(row.get("tree_decisions",0)
                for row in data.values()),groups={"all":totals(data.values())})
    for tag in ("change","missing"):
        for s in ("",*(f"{n:02}" for n in range(4,9))):
            result["groups"][tag+s]=totals(x for k,x in data.items() if
                    k.split("-")[0]==tag and (not s or k.split("-")[2]==s))
    save(out,result)
    if cost:
        save(cost,dict(cpu=process_time()-start[0],wall=perf_counter()-start[1],
                       sha256=sha256(out.read_bytes()).hexdigest()))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder",type=Path,default=Path("results/round-panel"))
    p.add_argument("--seed",required=True)
    p.add_argument("--root",type=Path,default=Path("results"))
    p.add_argument("--search",type=Path,default=Path("results/round-agents"))
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cost",type=Path)
    run(**vars(p.parse_args()))
