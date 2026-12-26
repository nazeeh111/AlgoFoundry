"""Exploration of previously seen development data. All 1,071 exposed."""
from pathlib import Path
from time import process_time
from collections import Counter
import numpy as np
import sys
from algofoundry.frontier import INITIAL,Ranker,Outcome,candidates,charge,encode,partition
from algofoundry.train_frontier import step
from algofoundry.train_correction import COUNTS,STAGES
from algofoundry.scan_search import save

class Map:
    def __init__(self,p):
        with np.load(p,allow_pickle=False) as f:
            self.h=int(f["h"])
            self.features=f["features"]
            self.ok=f["ok"]
            self.costs=f["costs"]
            self.tag=str(f["tag"])
            self.key=str(f["key"])
        self.rows={}
        self.log={}
    def observe(self,j):
        if j not in self.rows:
            self.rows[j]=tuple(map(encode,self.features[j-2]))
        return self.rows[j]
    def price(self,j):
        k=j-(1<<self.h)
        if j not in self.log:
            self.log[j]=Outcome(bool(self.ok[k]),0,float(self.costs[k]))
        return self.log[j]
    def score(self,model):
        a,b=candidates(self,model)
        return int(not self.ok[a-2**self.h])*(1+int(not self.ok[b-2**self.h]))

STAGES=STAGES+(("heat",),("aperture",))
def run(args):
    datasets=[]
    root=Path("work/next")
    start=process_time()
    for name in ('earlier','fields'):
        datasets.extend(Map(p) for p in sorted((root/name).glob("*.npz")))
    groups=[[t for t in datasets if t.tag in fam] for fam in STAGES]
    assert tuple(map(len,groups))==COUNTS+(216,216)
    print("cpu",round(process_time()-start,3),flush=True)
    def assess(model):
        return [sum(t.score(model) for t in g) for g in groups]
    print("initial",assess(INITIAL),assess(Ranker.axis("damped")),flush=True)
    print("cpu",round(process_time()-start,3),flush=True)
    for arg in args:
        variant,_,how=arg.partition('-')
        direct=how=="direct"
        if how=="reverse":
            batches=groups[::-1]
        elif how=="all":
            batches=[sum(groups,[])]
        else:
            batches=groups
        for t in datasets:t.log={}
        model=INITIAL
        trees=[]
        rows=[]
        history=[]
        for stage,group in enumerate(batches):
            model,log=step(trees,rows,model,group,variant,direct)
            report=log["certificate"]
            values=assess(model)
            if report:
                print('   ',report["x"],report["y"],report["loss"],report["count"],sum(report['tiles']),sum(report["priced"]),flush=True)
            print(arg,stage+1,values,sum(values),sum(len(t.log) for t in trees),"cpu",round(process_time()-start,3),flush=True)
            log.pop('admission')
            history.append(dict(values=values,**log))
        save(root/("pilot-"+arg+".json"),history)

if __name__=="__main__":
    run(sys.argv[1:] or ["mixed","binary","mixed-direct","continuous","mixed-all","mixed-reverse","reverse","pooled"])
