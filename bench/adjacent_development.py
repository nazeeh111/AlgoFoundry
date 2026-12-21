"""Pilot learning of a decision between neighbors on previously used grids."""
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
from time import process_time,perf_counter
import argparse
import numpy as np

from algofoundry.adjacent_data import cached,follow
from algofoundry.adjacent_model import Batch,Policy,initialize,encode,train
from algofoundry.adjacent import RULES
from algofoundry.scan import check
from algofoundry.scan_search import read,save


def run(src,cache,out,cost=None):
    start=process_time(),perf_counter()
    tasks=[]
    names=[]
    data=read(src/"inputs.json")
    check(data["early"] and data==read(cache/"inputs.json") and len(data["inputs"])==252,"pilot inputs")
    for name in sorted(data["inputs"]):
        d=read(src/(name+".json"))
        tasks.append((d,cached(d,cache/(name+".z"))))
        names.append(name)
    groups={t:[i for i,(r,_) in enumerate(tasks) if r["spec"]["family"]==t]
            for t in ("derivative","forecast","block")}
    check([len(z) for z in groups.values()]==[192,30,30],"wrong pilot")
    def measure(loc):
        success=[]
        for (r,a),i in zip(tasks,loc,strict=True):
            success.append(r["costs"][i]<=F(r["limit"])*(1<<r["bits"]))
        return dict(indices=loc,hits=[sum(success[i] for i in group) for group in groups.values()])
    trials={name:measure([d["indices"][name] for d,t in tasks]) for name in RULES}
    trials["ceiling"]=measure([r["costs"].index(min(r["costs"])) for r,t in tasks])
    for key,r in trials.items():
        print(key,r["hits"],flush=True)
    stats={}
    setup=dict(cpu=process_time()-start[0],wall=perf_counter()-start[1])
    rng=np.random.default_rng(101)
    batches=[[(tasks[j]) for j in indexes] for indexes in rng.permutation(groups["derivative"]).reshape(-1,8)]
    order=rng.integers(len(batches),size=192).tolist()
    for mode in ("learn","linear","forced","excess","broken","uniform"):
        begin=process_time(),perf_counter()
        prepared=[Batch.make(batch,mode,np.random.default_rng(818+j)) for j,batch in enumerate(batches)]
        w=initialize(101,mode=="linear")
        record=dict(history=[],weights={},eval={})
        def observe(k):
            record["weights"][k]=encode(w)
            policy=Policy(record["weights"][k])
            ans=measure([follow(t,policy) for d,t in tasks])
            record["eval"][k]=ans
            print(mode,k,ans["hits"],flush=True)
        observe(0)
        for j,step in enumerate(train(w,prepared,order),1):
            record["history"].append(step)
            if j in (48,96,192):
                observe(j)
        trials[mode]=record
        stats[mode]=dict(cpu=process_time()-begin[0],wall=perf_counter()-begin[1])
    save(out,dict(tasks=names,groups=list(groups),trials=trials,
                  manifest=sha256((src/"inputs.json").read_bytes()).hexdigest()))
    if cost:
        save(cost,dict(setup=setup,timing=stats))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--src",type=Path,required=True)
    p.add_argument("--cache",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cost",type=Path)
    run(**vars(p.parse_args()))
