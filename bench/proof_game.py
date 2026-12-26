"""Commit to a randomized order before learning which proofs are available."""
from argparse import ArgumentParser
from pathlib import Path
from algofoundry.proof_game import game
from algofoundry.readout import supports
from algofoundry.train_correction import clock,duration,read,save
from .proof_map import records


def run(out,timing):
    stamp=clock()
    data=read("results/program-map.json")
    store=records()
    values,observed=zip(*(store[tuple(r)] for s in read("results/unpriced-sequence.json") for r in s))
    results=game(values,observed,[supports(row) for row in data["rules"]],data["samples"]["history"])
    save(timing,duration(stamp))
    save(out,results)
    print(results["p_second"],results["worst"],results["mass"],results["unrestricted_response"],flush=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--timing",required=True,type=Path)
    run(**vars(p.parse_args()))
