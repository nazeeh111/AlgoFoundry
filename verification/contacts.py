"""Audit the prospectively registered omission study using independent training code.

Run from the repository root. Every omitted model starts from the first
rule and an empty log. No training observation is taken from validation.
The test reader derives all paths from the reconstructed weights.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction
from hashlib import sha256,shake_256
from math import comb,isfinite
from pathlib import Path
import json
import runpy

r=runpy.run_path(str(Path(__file__).with_name("retraining.py")))
read,check,save,Replay=(r[x] for x in ("read","check","save","Replay"))
SEED="d5eade77ea7d7ba7cb0fe9bfe881b99a8a0397e8"
COUNTS=(("derivative",40,12),("block",10,5),("forecast",10,5),
        ("change",25,12),("missing",25,12),("cycle",25,12),("surface",25,12))
ARMS=("gap","error","random")
MODES=("initial","baseline",*ARMS)
POP="61d8647fbdde8582e0330514e16972eba4481da1094566f7eb260468626fbc1b"


def sample(seed,j,test):
    source=Path("results/correction-inputs.json")
    check(sha256(source.read_bytes()).hexdigest()==POP,"changed source geometries")
    data=read(source)
    namespace=f"{seed}/restore/{j}/"
    for fam,n,v in COUNTS:
        if seed=="fixtures":
            n,v=3,1
        serialized=set()
        for row in data:
            spec=row["spec"].copy()
            if spec["family"]==fam:
                del spec["noise"],spec["tolerance"]
                serialized.add(json.dumps(spec,sort_keys=True,separators=(",",":")))
        order=sorted(serialized,key=lambda t:sha256((namespace+"skeleton/"+t).encode()).hexdigest())
        for i in range(n if test else 0,n+v if test else n):
            key=f"{fam}-{i:02}"
            spec=json.loads(order[i])
            if fam=="surface":
                rank=comb(spec["degree"]+2,2)
            elif fam=="cycle":
                rank=spec["degree"]+1+(spec["drift"]+1)*(spec["period"]-1)
            else:
                rank=spec["k"]+1
            count=rank+spec["size"]
            buf=shake_256((namespace+key+"/uncertainty").encode()).digest(count+1)
            yield key,dict(spec,noise=[9+(x%23) for x in buf[:count]],tolerance=f"1/{40+buf[-1]%161}")


def load(root,seed,j,test):
    d=read(root/("test" if test else "source")/f"{j:02}.json")
    check(d["cohort"]==j,"incorrect cohort")
    keys=[]
    tasks=[]
    costs=Counter()
    for row,(key,spec) in zip(d["references"],sample(seed,j,test),strict=True):
        ref=row["reference"]
        doc=ref["proof"]
        check(key==row["key"] and doc["spec"]==spec,"wrong sampled problem "+key)
        check(ref["status"]=="success" and ref["work"]["continuous"]<=50000,"unsolved problem")
        t=Replay(doc)
        check(row["proof_nodes"]==t.lower,"exclusion certificate size")
        keys.append(key)
        tasks.append(t)
        costs.update(ref["work"])
        costs["proof_nodes"]+=t.lower
    return tasks,keys,d["result"],costs


def selected(seed,j,keys,scores):
    ties=[sha256(f"{seed}/restore/{j}/pick/{key}".encode()).hexdigest() for key in keys]
    def by(name,i):
        d=scores[i]
        if name=="gap":
            return (-d["gap"],not d["moved"],ties[i])
        if name=="error":
            return (-d["loss"],ties[i])
        return (ties[i],)
    return {name:sorted(range(len(keys)),key=lambda i:by(name,i))[:3] for name in ARMS}


def train(root,seed,j):
    tasks,keys,record,charge=load(root,seed,j,False)
    w,books,section=r["cold"](tasks,record["stages"])
    base_trials=sum(map(len,books))
    check(w==record["baseline"],"different base")
    scores=record["scores"]
    added=r["check_contacts"](tasks,books,section,scores,record["extra"])
    arms=selected(seed,j,keys,scores)
    ids=sorted(set(i for g in arms.values() for i in g))
    check(set(record["variants"])==set(map(str,ids)) and set(record["choices"])==set(arms),
          "different selection indices")
    base=r["tally"](tasks,w)
    check(base["loss"]==section[2]["loss"],"wrong base on training set")
    variants={}
    for i in ids:
        raw=record["variants"][str(i)]
        a,history,tail=r["cold"](tasks,raw["stages"],i)
        missing=r["tally"]([tasks[i]],a)
        direct=tail[2]["loss"]+missing["loss"]
        check(direct==r["tally"](tasks,a)["loss"],"direct train cost")
        end,fresh=r["recheck"](tasks,books,w,a,raw["fit"])
        actual=r["tally"](tasks,end)
        check(actual["loss"]<=min(direct,base["loss"]),"lost endpoint")
        billed=sum(map(len,history))+missing["trials"]+fresh
        expect=dict(key=keys[i],alternative=a,trained=end,stages=raw["stages"],fit=raw["fit"],
                    omission=missing["loss"],direct=direct,loss=actual["loss"],
                    restored_trials=missing["trials"],fresh=fresh,trials=billed)
        check(raw==expect,"misreported intervention")
        variants[i]=actual,end,billed
    check(sum(len(t.outcomes) for t in tasks)==record["union"],"unique source queries")
    report=dict(union=record["union"],distinct_retrainings=len(ids),
                strict=sum(s["gap"]>0 for s in scores),diagnosis=added,reference=charge,
                charged={"baseline":base_trials},decisions={},train={"baseline":base})
    models=dict(initial=r["START"],baseline=w)
    for name,picks in arms.items():
        loss=base["loss"]
        best=None
        trials=added if name=="gap" else 0
        for i in picks:
            rec,model,cost=variants[i]
            trials+=cost
            if rec["loss"]<loss:
                loss=rec["loss"]
                best=i
        winner=w if best is None else variants[best][1]
        check(record["choices"][name]==dict(indices=picks,chosen=best,source_loss=loss,
              trials=trials,model=winner),"different intervention decision")
        models[name]=winner
        report["train"][name]=base if best is None else variants[best][0]
        report["decisions"][name]=dict(candidates=picks,selected=best)
        report["charged"][name]=trials+base_trials
    report["actual"]=base_trials+added+sum(v[2] for v in variants.values())
    return report,models


def evaluate(root,seed,j,models):
    tasks,keys,res,charges=load(root,seed,j,True)
    check(set(res)==set(models)==set(MODES),"control roster")
    totals={}
    for name,w in models.items():
        rows=[]
        for key,t in zip(keys,tasks,strict=True):
            visits=r["omitted"]["trial"](t,w)
            paths=[dict(path=o["path"],price=o["cost"],success=o["success"]) for o in visits]
            rows.append(dict(key=key,paths=paths))
        totals[name]=r["tally"](tasks,w)
        check(res[name]==dict(loss=totals[name]["loss"],trials=rows),"validation replay "+name)
    return totals,charges


def timing(clocks,j,record):
    a,b=(read(clocks/f"{mode}-{j:02}.json") for mode in ("train","test"))
    ids={str(i) for row in record["decisions"].values() for i in row["candidates"]}
    check(set(a["calls"])==ids|{"base","diagnostic"},"incomplete timing records")
    def time(t):
        check(set(t)=={"cpu","wall"} and all(isfinite(x) and x>=0 for x in t.values()),"invalid cost")
        return t
    source=a["calls"]
    t={"source_geometry":time(a["prepare"]),"all_training":time(a["overall"]),
       "test_geometry":time(b["prepare"]),"all_testing":time(b["overall"]),
       "baseline":time(source["base"]),"diagnostic":time(source["diagnostic"])}
    for name in ARMS:
        keys=["base"]+(["diagnostic"] if name=="gap" else [])
        keys.extend(str(i) for i in record["decisions"][name]["candidates"])
        t[name]={f:sum(time(source[k])[f] for k in keys) for f in ("cpu","wall")}
    return t


def sign(values):
    wins=sum(v>0 for v in values)
    losses=sum(v<0 for v in values)
    n=wins+losses
    p=Fraction(sum(comb(n,j) for j in range(wins,n+1)),2**n)
    return dict(wins=wins,losses=losses,ties=len(values)-n,advantage=sum(values),
                probability=str(p),positive=sum(values)>0 and p<Fraction(1,20))


def summary(rows):
    def sum_rows(values):
        t=Counter()
        for v in values:
            t.update(v)
        return dict(t)
    def aggregate(entry):
        names=rows[0][entry]
        return {m:sum_rows(row[entry][m] for row in rows) for m in names}
    tests={}
    for part in ("train","test"):
        tests[part]={m:sign([d[part][m]["loss"]-d[part]["gap"]["loss"] for d in rows])
                     for m in ("baseline","error","random")}
    aux=("union","distinct_retrainings","strict","diagnosis","actual")
    return dict(train=aggregate("train"),test=aggregate("test"),tests=tests,timing=aggregate("timing"),
                charged=sum_rows(d["charged"] for d in rows),source=sum_rows(d["reference"] for d in rows),
                validation=sum_rows(d["validation"] for d in rows),**{f:sum(d[f] for d in rows) for f in aux},
                training_advantage=all(tests["train"][k]["advantage"]>0 for k in ("random","error")),
                transfer_advantage=all(z["positive"] for z in tests["test"].values()))


def run(root,clocks,fixture,out):
    n,seed=(1,"fixtures") if fixture else (18,SEED)
    check(read(root/"settings.json")==dict(seed=seed,slots=3,cohorts=n,fixture=fixture),"seed or protocol")
    rows=[]
    for j in range(n):
        info,models=train(root,seed,j)
        print("Retrained cohort",j,flush=True)
        info["test"],info["validation"]=evaluate(root,seed,j,models)
        info["timing"]=timing(clocks,j,info)
        rows.append(info)
    result=summary(rows)
    print(result,flush=True)
    if out:
        save(out,dict(aggregate=result,cohorts=rows,seed=seed))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/contacts"))
    p.add_argument("--clocks",type=Path,default=Path("results/contacts-time"))
    p.add_argument("--fixture",action="store_true")
    p.add_argument("--out",type=Path)
    run(**vars(p.parse_args()))
