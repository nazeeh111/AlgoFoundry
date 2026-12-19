from algofoundry.graph import *
from algofoundry.sources import source
from algofoundry.matrix import synthesize
from algofoundry.specialize import compile_scores
from pathlib import Path
import json
dst=Path('build/adapt')
dst.mkdir(exist_ok=True)
def evaluate(method, **kw):
    costs=[]
    for tasks in dev:
        ps=synthesize(tasks,method,**kw)
        costs.append([sum(len(p["ops"]) for p in ps),sum(p['cpu_us'] for p in ps)])
    print(method,kw,costs,flush=True)
    return costs
dev=[source(f,120,1093+i) for i,f in enumerate(["dense","sparse","echo"])]
for method in ["greedy","conflict","look","roll","scarce","uct"]:
    evaluate(method, width=12,attempts=6 if method=="uct" else 1)
w=init(43)
prev=dst/"start.af"
save(w,prev)
evaluate("graph",weights=prev,width=12)
experiments=[]
used=sum(dev,[])
for i,(family,count,teacher) in enumerate([("dense",220,"graph"),("sparse",840,"graph"),("echo",340,"graph")]):
    data=source(family,count,8801+i,used)
    used.extend(data)
    records,info=collect(data,101+13*i,prev,dst/f"phase{i}.jsonl.gz",width=12,teacher=teacher)
    print("experience",i,info,flush=True)
    experiments.extend(records)
    start=time.process_time()
    report=train(w,experiments,127+i,epochs=8,batch_size=96,lr=.012/(1+.25*i),beta=1.9)
    prev=dst/f"phase{i}.af"
    save(w,prev)
    w=load(prev)
    print("trained",i,report,time.process_time()-start,flush=True)
    evaluate("graph",weights=prev,width=12)
    table=compile_scores(w)
    print("top",sorted(table,key=table.get,reverse=True)[:10],flush=True)
