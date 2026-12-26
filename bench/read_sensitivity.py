"""Reconstruct field costs over tied training minimizers after all deployments."""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

from algofoundry.dispatch import thresholds
from algofoundry.query_order import proofs
from algofoundry.train_correction import clock,duration,read,save
from algofoundry.two_attempts import require
from bench.fit_order import example_bank
from bench.memory_range import children,solve


def samples(fields,orders,fam):
    keys=read(fields/"run.json")["keys"]
    require(len(keys)==432 and read(orders/"summary.json")["groups"][fam]["cases"]==216,
            "transfer test must be closed")
    test=[]
    charges=Counter()
    for name in keys:
        if not name.startswith(fam+"-"):
            continue
        file=name+".json"
        record=read(fields/"cases"/file)
        store=read(orders/file)
        r=record["reference"]
        origin=F(r["real"])*(1<<r["bits"])
        caps=thresholds(origin,origin*F(record["spec"]["tolerance"]))
        q=store["paths"]
        require(q==len(store["stored"])==1<<(int(name.split("-")[2])-1),"missing readings")
        for x in store["stored"]:
            p=proofs(x,caps)
            mass=256//q
            test.extend([(x,p)]*mass)
            charges.update(paths=1,direct=int(not p),weighted=mass)
    require(len(test)==216*256 and charges["paths"]==18144,"different task weighting")
    return test,dict(charges)


def run(fields,orders,binary,out,timing,shape):
    out.mkdir(parents=True,exist_ok=False)
    start=clock()
    bank=example_bank(Path("results/read-store"))
    data={"stage-5":sum(read("results/unpriced-sequence.json"),[]),
          "balanced":read("results/unpriced/balanced.json")["inputs"]}
    times={"source":duration(start)}
    for family in ("heat","aperture"):
        tick=clock()
        test,info=samples(fields,orders,family)
        times[family]=duration(tick)
        for name,group in data.items():
            title=family+"-"+name
            train=[bank[k,p] for k,p in group]
            ref=read("results/read-memory/"+name+".json")
            tick=clock()
            child=children()
            result=solve(binary,train,test,ref,shape)
            sub=children()-child
            host=duration(tick)
            times[title]=dict(wall=host["wall"],cpu=host["cpu"]+sub,solver_cpu=sub,parent_cpu=host["cpu"])
            save(out/(title+".json"),dict(result,exposure=info))
            print(title,info,result["possible_edges"],[result[v]["cost"] for v in ("best","worst")
                  if v in result],times[title],flush=True)
    save(timing,times)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--fields",type=Path,default=Path("results/fields"))
    p.add_argument("--orders",type=Path,default=Path("results/read-transfer"))
    p.add_argument("--binary",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    p.add_argument("--shape",action="store_true")
    run(**vars(p.parse_args()))
