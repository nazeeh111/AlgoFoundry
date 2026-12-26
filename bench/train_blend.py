"""Learn two linear tests under exact, universally verified constraints."""
from argparse import ArgumentParser
from pathlib import Path

from algofoundry.blend import learn
from algofoundry.screen import measure
from algofoundry.scan_search import read,save
from algofoundry.train_correction import prepare,clock,duration
from algofoundry.two_attempts import require


def run(out,timing):
    out.mkdir(parents=True,exist_ok=False)
    mark=clock()
    tasks={r["key"]:prepare(r) for r in read("results/correction-inputs.json")}
    times={"setup":duration(mark)}
    history=[]
    for j in range(1,6):
        initial=clock()
        stage=read(f"results/correction/fits/continuous/stage-{j}.json")
        for update in stage["updates"]:
            for key,samples in update["new"].items():
                t=tasks[key]
                for sample in samples:
                    path=tuple(map(int,sample["path"]))
                    require(path not in t.log,"repeated training observation")
                    obs=measure(t,path)
                    got=t.submit(path)
                    require(got.cost==sample["cost"] and list(got.coords)==sample["coords"],
                            "wrong training observation")
                    history.append((obs,got.cost))
            require(len(history)==update["measure"]["measured"],"trial count")
        times[f"measure-{j}"]=duration(initial)
        fit=clock()
        actor,stats=learn(history)
        times[f"train-{j}"]=duration(fit)
        print(j,len(history),[v["unresolved"] for v in stats],flush=True)
        save(out/f"stage-{j}.json",dict(model=actor.export(),results=stats))
    save(timing,times)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    run(**vars(p.parse_args()))
