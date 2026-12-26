"""Complete historical tree maps for internal development. No prospective data."""
from algofoundry.precision_search import prepare_problem
from algofoundry.two_attempts import Task
from algofoundry.train_correction import prepare,clock,duration,read,save
from math import isfinite
import numpy as np
from itertools import product
from pathlib import Path
import sys,json

HERE=Path('work/next')
SOURCES=['earlier','fields']
def stream(name):
    if name=='earlier':
        for r in read("results/correction-inputs.json"):
            yield r['key'],r['spec']['family'],lambda:prepare(r)
    elif name=='fields':
        for key in read('results/fields/run.json')['keys']:
            r=read(f"results/fields/cases/{key}.json")
            yield key,r['spec']['family'],lambda:Task(prepare_problem(r["spec"])[0],r["reference"]["bits"])
    else:raise ValueError(name)

def record(task):
    out=[]
    for j in range(task.h):
        for p in product((0,1),repeat=j):
            r=task.split(p)
            raw=np.asarray(r.raw)
            # Fifteen absolute-value forecasts, position and energy. Retain the
            # same pretrial observations available to both existing controls.
            t1=np.column_stack((r.costs,raw))
            assert t1.shape[0]==2 and np.isfinite(t1).all()
            out.append(t1)
    assert not task.log and not task.feedback
    series=[task.submit(p) for p in product((0,1),repeat=task.h)]
    paid=[r.cost for r in series]
    costs=np.asarray([float(r.loss) for r in series])
    successes=np.asarray([r.success for r in series])
    return np.vstack(out),costs,successes,list(map(str,paid))

def main(name):
    d=HERE/name
    d.mkdir(parents=True,exist_ok=True)
    stats=[]
    for j,(key,tag,build) in enumerate(stream(name)):
        file=d/f'{j:04}.npz'
        if file.exists():
            with np.load(file,allow_pickle=False) as f:
                assert str(f['key'])==key and str(f["tag"])==tag
                assert f["costs"].shape==f["ok"].shape and f['features'].shape[0]==2*(len(f["ok"])-1)
                stats.append((len(f['ok']),int(f['ok'].sum())))
            continue
        stamp=clock()
        task=build()
        features,costs,ok,price=record(task)
        tmp=file.with_suffix('.pending')
        with tmp.open("wb") as out:
            np.savez(out,tag=tag,key=key,h=task.h,features=features,ok=ok,costs=costs,prices=price,
                     time=list(duration(stamp).values()))
        tmp.replace(file)
        stats.append((len(ok),int(ok.sum())))
        if (j+1)%50==0:print(name,j+1,features.shape,flush=True)
    print(name,len(stats),sum(a for a,b in stats),sum(b>0 for a,b in stats),flush=True)
if __name__=="__main__":
    for k in sys.argv[1:]:main(k)
