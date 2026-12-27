"""Post-training ties under full labels. No deployment sees these labels."""
from argparse import ArgumentParser
from pathlib import Path
from algofoundry.center_fit import objective
from algofoundry.center_ties import optimal,windows
from algofoundry.centering import UNIT
from algofoundry.train_correction import read,save,clock,duration
from algofoundry.two_attempts import require
from .centering_data import digest
from .center_budget import reveal


def run(root,out,timing):
    t=clock()
    records=read(root/"traces.json")
    data=read(root/"inputs.json")
    source=read(root/"check.json")
    require(digest(data)==source["inputs"] and digest(records)==source["traces"],"population")
    answers=reveal(data,records)
    curves=[objective(r,a) for r,a in zip(records,answers,strict=True)]
    x=[r["features"] for r in records]
    prices=duration(t)
    fits=[]
    costs=[]
    for row in source["training"]["conditional"]:
        t=clock()
        n=row["n"]
        fit=optimal(x[:n],curves[:n],UNIT)
        costs.append(duration(t))
        require(fit["loss"]==row["minimum"],"tie optimality")
        fits.append(fit)
        print(n,len(fit["boxes"]),fit["midpoints"],fit["all_cuts"],costs[-1],flush=True)
    result=dict(models=fits,source=digest(source),windows=windows(fits))
    save(out,result)
    save(timing,dict(proof=digest(result),prices=prices,fits=costs))
    print("regions",result["windows"],flush=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/centering"))
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    run(**vars(p.parse_args()))
