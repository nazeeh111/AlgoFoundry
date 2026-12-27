"""Learn to select a discriminating training trial on an unpriced search tree."""
from argparse import ArgumentParser
from pathlib import Path
from random import Random
from algofoundry.trial_priority import FIELDS,UNIT,descriptors,learn,schedule
from algofoundry.train_correction import clock,duration,read,save
from algofoundry.two_attempts import require
from .centering_data import digest


def train(data,records):
    require(data["traces"]==digest(records) and data["method"]=="conditional","source alignment")
    features=[descriptors(schedule(x)) for x in records]
    seen=[]
    shifts=[]
    for layer in data["stages"]:
        seen.extend(tuple(q) for h in layer["trace"] for q in h["asks"])
        require(len(seen)==len({(i,j) for i,j,_ in seen})==layer["queries"]
                and all(i<layer["n"] for i,j,x in seen),"nonchronological query")
        coeff=learn(features,seen)
        shifts.append(dict(tasks=layer["n"],labels=len(seen),failures=sum(q[-1] for q in seen),
                           source=digest(seen),weights=coeff))
    permutation=[x for _,_,x in seen]
    Random(4510692).shuffle(permutation)
    shuffled=learn(features,[(i,j,x) for (i,j,_),x in zip(seen,permutation,strict=True)])
    return dict(stages=shifts,shuffled=shuffled,features=FIELDS,unit=UNIT,
                source=digest(data),traces=digest(records))


def run(root,out,timing):
    stamp=clock()
    result=train(read(root/"models/conditional.json"),read(root/"traces.json"))
    costs=duration(stamp)
    save(out,result)
    save(timing,dict(check=digest(result),fit=costs))
    print(result["stages"][-1],costs)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/centering"))
    for k in ("out","timing"):
        p.add_argument("--"+k,type=Path,required=True)
    run(**vars(p.parse_args()))
