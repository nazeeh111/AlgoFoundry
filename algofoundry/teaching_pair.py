"""Two engineered filters, unbounded perceptron weights and exact evaluation."""
from itertools import product
from pathlib import Path
import argparse
import json
import time

from .matrix import Matrix,validate
from .bridge import encode
from .cactus import as_matrix
from .compress import NAMES,bridge,ring,reconstruct,describe,dot,vector,write
from .ranker import synthesize_certified
from verification.structures import independent


def pack(name, parts):
    """Block diagonal matrices give disjoint conflicts even after scalar lifting."""
    rows=[]
    for i,tree in enumerate(parts):
        m,_=as_matrix(tree)
        cells=[[] for _ in range(m.m)]
        for r,c,*_ in m.edges:
            cells[r].append((i,c))
        rows.extend(cells)
    return encode(Matrix.sets(name,rows))


def teachers():
    pair=(bridge(1,(bridge(2),)*3),)*2
    f=pack("forest",[(bridge(2),),pair,(bridge(3),)*4])
    direct=bridge(1,(ring(4),))
    long=bridge(5,(ring(4),))
    inner=bridge(1,(((direct,),(),()),))
    h=pack("cyclic",[(( (direct,long,inner),),((direct,direct,direct),))])
    return f,h


def label(scalar):
    taps=[x for _,_,x,*_ in scalar.edges]
    g=reconstruct(taps)
    best,f=independent(g)
    return dict(taps=taps,features=describe(g),savings=f,maximum=best)


def choices(row,obs):
    good,bad=set(),set()
    for desc,val in zip(row["features"],row["savings"],strict=True):
        (good if val==row["maximum"] else bad).add(vector(obs,desc))
    return sorted(good-bad),sorted(bad)


def fit(examples):
    """Try a safe feature vector per example and learn against every unsafe one."""
    attempts=[]
    for obs in range(len(NAMES)):
        pairs=[choices(row,obs) for row in examples]
        for winners in product(*(good for good,bad in pairs)):
            constraints=[]
            for chosen,(_,bad) in zip(winners,pairs):
                constraints.extend(sorted(tuple(a-b for a,b in zip(chosen,rival)) for rival in bad))
            w=(0,0,0,0)
            epochs=[]
            for _ in range(128):
                changed=0
                for x in constraints:
                    if dot(w,x)<=0:
                        w=tuple(a+b for a,b in zip(w,x))
                        changed+=1
                epochs.append([w,changed])
                if all(dot(w,x)>0 for x in constraints):
                    break
            success=all(dot(w,x)>0 for x in constraints)
            attempts.append(dict(obs=obs,proposed=winners,epochs=epochs,passed=success))
            if success:
                return dict(head=dict(obs=obs,w=w),attempts=attempts)
    return dict(head=None,attempts=attempts)


def train(folder):
    folder.mkdir(parents=True,exist_ok=True)
    examples=[label(t) for t in teachers()]
    source=write(folder/"labels.json",examples)
    fits={}
    for name,ids in [("forest",[0]),("cyclic",[1]),("joint",[0,1]),("reverse",[1,0])]:
        result=fit([examples[i] for i in ids])
        updates=sum(e[1] for trial in result["attempts"] for e in trial["epochs"])
        result["updates"]=updates
        fits[name]=result
        print(name,result["head"],"proposals",len(result["attempts"]),"updates",updates,flush=True)
    frozen=write(folder/"fits.json",fits)
    write(folder/"freeze.json",dict(source=source,fits=frozen))


def evaluate(folder):
    # Late imports. Fitting sees task outcomes but no characterization.
    from .compress_test import compare,counterexample,closed
    from .specialize import load_table
    from .core import ROOT
    import hashlib
    freeze=json.loads((folder/"freeze.json").read_bytes())
    for k,file in [("source","labels.json"),("fits","fits.json")]:
        if hashlib.sha256((folder/file).read_bytes()).hexdigest()!=freeze[k]:
            raise ValueError("invalid training record")
    fits=json.loads((folder/"fits.json").read_bytes())
    actors={name:item["head"] for name,item in fits.items() if item["head"]}
    base=json.loads((ROOT/"results/compression/joint.json").read_bytes())
    for key in ("exact","perceptron"):
        actors[key]={k:base[key]["late"][k] for k in ("obs","w")}
    prior=load_table(ROOT/"checkpoints/research/101/echo.table.json")
    cases=json.loads((ROOT/"results/basis/cases.json").read_text())
    example=json.loads((ROOT/"results/cycles/obstruction.json").read_text())
    obstruction=list(map(set,example["adjacency"]))
    cores=closed()
    certs={name:counterexample(h,prior,cases,obstruction,cores) for name,h in actors.items()}
    stats,programs=compare(actors,prior)
    for name,head in actors.items():
        s=stats["methods"][name]
        s["universal"]=certs[name]["universal"]
        print(name,s,flush=True)
    write(folder/"report.json",dict(panel=stats,certificates=certs))
    if "joint" in actors and certs["joint"]["universal"]:
        w=actors["joint"]
        cfg=dict(observation=NAMES[w["obs"]],coefficients=w["w"],order=["d","s","bd","bs"])
        write(folder/"priority.json",cfg)
        results=[]
        for scalar in teachers():
            p,proof=synthesize_certified(scalar,folder/"priority.json",audit=True)
            validate(scalar,p)
            if scalar.direct-len(p["ops"])!=label(scalar)["maximum"]:
                raise ValueError("wrong teacher circuit")
            results.append(dict(problem=vars(scalar),program=p,proof=proof))
        write(folder/"circuits.json",results)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=Path("build/pair"))
    p.add_argument("--evaluate",action="store_true")
    a=p.parse_args()
    start=time.process_time()
    (evaluate if a.evaluate else train)(a.out)
    print("CPU seconds",round(time.process_time()-start,5))
