"""Swap just the weights in the deployed measurement engine, then restore.

The alternative fits the first 75 profiles. This retrospective check
compares against independent evaluations of the two rational maps.
"""
from collections import Counter
from fractions import Fraction
from pathlib import Path
import argparse
import gzip
import json
from algofoundry.law_trial import options,read,run_case
from algofoundry.interaction import require


def run():
    evidence=read(Path("results/sparsity.json"))["variant"]
    expected={x["tag"]:x for x in evidence["cases"]}
    base,policy=options(Path("results/laws"))["final"]
    alternate=dict(base,weights=evidence["alternative"])
    require(base==read(Path("model/law.json")) and base!=alternate,"unverified starting weights")
    rows=[]
    tally=Counter()
    for path in sorted(Path("results/law-output").glob("*-*.json.gz")):
        frozen=json.loads(gzip.decompress(path.read_bytes()))
        tag=frozen["tag"]
        answers=run_case(frozen["task"],{"changed":(alternate,policy),"restored":(base,policy)})
        changed,restored=answers["changed"],answers["restored"]
        require(restored==frozen["results"]["final"],"did not reproduce "+tag)
        require(changed["history"][:8]==restored["history"][:8],"changed evidence "+tag)
        before=changed["predictions"][0]
        after=restored["predictions"][0]
        require(before["inputs"]==after["inputs"] and before["pattern"]==after["pattern"],
                "changed first prediction task")
        require(Fraction(before["predicted"])==Fraction(expected[tag]["alternative"]) and
                Fraction(after["predicted"])==Fraction(expected[tag]["chosen"]) and
                before["predicted"]!=after["predicted"],"intervention did not propagate")
        reason=changed["proof"].get("rejected")
        rows.append(dict(tag=tag,changed_valid=changed["valid"],changed_labels=changed["labels"],
                         changed_order=changed["proof"].get("order"),rejected=reason,
                         restored_valid=restored["valid"],first_input=before["inputs"],
                         changed_prediction=before["predicted"],restored_prediction=after["predicted"]))
        tally.update(dict(changed_exact=int(changed["valid"]),restored_exact=int(restored["valid"]),
                          equal_prefix=1,changed_answer=1,changed_rejected=int(bool(reason)),
                          restored_trace=1))
        if len(rows)%20==0:
            print(len(rows),dict(tally),flush=True)
    require(len(rows)==114,"intervention coverage")
    print(len(rows),dict(tally),flush=True)
    return dict(totals=tally,rows=rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--create",action="store_true")
    args=parser.parse_args()
    result=run()
    path=Path("results/law-intervention.json")
    if args.create:
        with path.open("x") as target:
            target.write(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n")
    require(read(path)==result,"intervention changed")
