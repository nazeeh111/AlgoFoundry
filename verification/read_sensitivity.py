"""Independent weighted ranges for the post-deployment diagnostic.

The transfer reader checks every physical measurement first. This
separate check uses its pinned integer thresholds and the actual path
count of each task. The scores do not alter a deployed policy.
"""
from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
import runpy

HERE=Path(__file__).parent
ranges=runpy.run_path(str(HERE/"memory_range.py"))
audit=runpy.run_path(str(HERE/"read_transfer.py"))
m,base,D,read,check,raw,ALL=(ranges[k] for k in ("m","base","D","read","check","raw","ALL"))


def fixed(data,checkpoints):
    """Total settled paths on every subset via bit sets, grouped by mass."""
    weighted={s:0 for j in range(D+1) for s in map(frozenset,combinations(range(D),j))}
    by_mass={}
    for row,w in zip(data,checkpoints,strict=True):
        by_mass.setdefault(w,[]).append(row)
    for mass,rows in by_mass.items():
        by_set=m["solved"](rows)
        for s in weighted:
            weighted[s]+=mass*(len(rows)-by_set[s].bit_count())
    return weighted


def fixed_range(train,live):
    values={frozenset():(0,0,0)}
    for i in range(1,D+1):
        for s in map(frozenset,combinations(range(D),i)):
            options=[]
            for j in s:
                q=s-{j}
                val,a,b=values[q]
                options.append((val+train[q],a+live[q],b+live[q]))
            cost,low,_=min(options)
            high=max(z for t,y,z in options if cost==t)
            values[s]=cost,low,high
    opt,lo,hi=values[ALL]
    return opt,[lo,hi]


def contrast(data,weights,model,goal):
    total=sum(c*base["price"](model,x,h) for (x,h),c in zip(data,weights,strict=True))
    check(total==goal,"incorrect deployed cost")
    return total


def load(fields,orders,family):
    labels=[]
    masses=[]
    total=0
    direct=0
    for key in audit["control"]["keys"](False):
        if not key.startswith(family+"-"):
            continue
        row=read(fields/"cases"/(key+".json"))
        saved=read(orders/(key+".json"))
        ref=F(row["reference"]["real"])*(1<<row["reference"]["bits"])
        coeff=audit["compiled"](ref,ref*F(row["spec"]["tolerance"]))
        n=1<<(len(row["spec"]["channels"])-1)
        check(len(saved["stored"])==n,"wrong number of vectors")
        for x in saved["stored"]:
            hits,sign=audit["classify"](x,coeff)
            direct+=int(sign is None)
            labels.append((x,{audit["SUPPORT"][i] for i in hits}))
            masses.append(256//n)
        total+=n
    check(total==18144 and sum(masses)==55296,"path count")
    return labels,masses,dict(paths=total,direct=direct,weighted=sum(masses))


def check_run(fields,orders,location):
    scores=read(orders/"summary.json")["groups"]
    schedules={"stage-5":sum(read(Path("results/unpriced-sequence.json")),[]),
               "balanced":read(Path("results/unpriced/balanced.json"))["inputs"]}
    bank=m["bank"](Path("results"))
    single=read(Path("results/read-order-check.json"))["verified"]
    source={}
    for k,seq in schedules.items():
        rows=[bank[j,p] for j,p in seq]
        w=read(Path("results/read-memory")/(k+".json"))
        single[k]=ranges["validate_gaps"](rows,read(Path("results/read-order")/(k+".json")),single[k])
        base["certify"](rows,w)
        source[k]=rows,w,fixed(rows,[1]*len(rows))
    results={}
    for fam in ("heat","aperture"):
        data,weights,info=load(fields,orders,fam)
        live=fixed(data,weights)
        for k,(rows,w,fit) in source.items():
            name=fam+"-"+k
            saved=read(location/(name+".json"))
            check(info==saved["exposure"],"different task collection")
            objective,f=fixed_range(fit,live)
            check(objective==single[k]["static"],"static training minimum")
            engine=ranges["Forward"](rows,data,w["first"],weights)
            result=engine.compute(w,rows)
            a=engine.one(single[k]["optimal_gaps"],single[k]["adaptive"])["range"]
            del engine
            for j,t in enumerate(("best","worst")):
                program=saved[t]["program"]
                check(program["first"]==w["first"] and len(program["cuts"])==w["minimum_cuts"] and
                      sorted(set(program["cuts"]))==program["cuts"] and
                      len(program["orders"])==len(program["cuts"])+1 and
                      all(order[0]==w["first"] and sorted(order)==list(range(D)) for order in program["orders"]),
                      "wrong program class")
                check(sum(base["price"](program,x,h) for x,h in rows)==w["second_lower"],"training cost")
                check(saved[t]["cost"]==result["range"][j],"false extreme")
                contrast(data,weights,program,saved[t]["cost"])
            arms=read(Path("results/read-order")/(k+".json"))
            counts=scores[fam]["scaled"]
            for item,label,domain in (("static",k+"-static",f),("adaptive",k,a)):
                total=sum(mass*m["play"](arms[item],x,h) for (x,h),mass in zip(data,weights,strict=True))
                check(domain[0]<=total==counts[label]<=domain[1],"not the same deployed program")
            lookup=sum(mass*base["price"](w["program"],x,h) for (x,h),mass in zip(data,weights,strict=True))
            check(result["range"][0]<=lookup<=result["range"][1],"canonical lookup outside range")
            result.update(static=f,one=a,selected=[counts[k+"-static"],counts[k],lookup],
                  one_dominates_static=a[1]<f[0],one_dominates_lookup=a[1]<result["range"][0],
                  lookup_dominates_static=result["range"][1]<f[0])
            results[name]=result
            print(name,result,flush=True)
    return results


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--fields",type=Path,default=Path("results/fields"))
    p.add_argument("--orders",type=Path,default=Path("results/read-transfer"))
    p.add_argument("--location",type=Path,default=Path("results/read-sensitivity"))
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    results=check_run(args.fields,args.orders,args.location)
    with args.out.open("xb") as f:
        f.write(raw(results))
