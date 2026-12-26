"""Retrospective maximum flexibility control, with no target-family inputs."""
from argparse import ArgumentParser
from pathlib import Path

from algofoundry.read_memory import synthesize,Memory,price
from algofoundry.train_correction import read,save,clock,duration
from bench.fit_order import example_bank


def run(out,timing):
    out.mkdir(parents=True,exist_ok=False)
    stamp=clock()
    source=example_bank(Path("results/read-store"))
    other=read("results/unpriced/balanced.json")["inputs"]
    schedules=read("results/unpriced-sequence.json")
    costs={"setup":duration(stamp)}
    programs={}
    rows=[]
    for i,group in enumerate([*schedules,other],1):
        if i==6:
            old,rows=rows,[]
        rows.extend(source[k,p] for k,p in group)
        key="balanced" if i==6 else f"stage-{i}"
        stamp=clock()
        r=synthesize(rows)
        costs[key]=duration(stamp)
        save(out/(key+".json"),r)
        print(key,len(rows),r["exact"],r["second_lower"],r.get("minimum_cuts"),r["extra"],flush=True)
        if r["exact"]:
            programs[key]=Memory.load(r["program"])
    scores={k:{tag:sum(price(w.order(x),h,12) for x,h in records) for tag,w in programs.items()}
            for k,records in (("original",old),("balanced",rows))}
    save(out/"scores.json",scores)
    print(scores,flush=True)
    save(timing,costs)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--out",required=True,type=Path)
    cli.add_argument("--timing",required=True,type=Path)
    run(**vars(cli.parse_args()))
