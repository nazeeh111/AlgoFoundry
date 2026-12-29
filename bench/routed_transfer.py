"""Follow-up intervention, replay and a single comparison from old weights.

The student starts at zero. A fixed cap counts margin evaluations inside
the fit, including the final scan. The mask search uses only the last
block and is shared by all conditions. Teacher choice never changes it.
"""
from argparse import ArgumentParser
from itertools import permutations
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from algofoundry.routed import require,SUBSETS
from algofoundry.routed_transfer import unresolved
from bench.routed_train import pack,pool
from bench.routed_student import BUDGET,individual,examples,identify,refit
from verification.routed import archive,errors,universe

DEST=Path("results/routed/transfer.json")


def compute():
    block=examples()
    current=pool(block)
    mask,count=identify(current)
    require(len(current)==97 and mask==31 and count==164,"unexpected source")
    # Only the entering weights pass from the archive to the individual runs.
    # The complete teaching set is available separately to the replay control.
    training=archive()
    earlier={name:training["policies"][name] for name in ("initial","two","three")}
    def teacher(w):
        return dict(mask=255,weights=list(w),subsets=list(SUBSETS))
    teachers={**earlier,"quiet":teacher([-1]+[0]*7),
              "inverted":teacher([-x for x in earlier["three"]["weights"]])}
    rows={key:individual(current,mask,t) for key,t in teachers.items()}
    rows["warm"]=refit(current,mask,[],earlier["three"]["weights"])
    rows["replay"]=refit(current,mask,pool(training["blocks"][0]+training["blocks"][1]))
    # A sign is the only part of the proposal used. Compute a single result per sign.
    signs={}
    for w in sorted(set(permutations(earlier["three"]["weights"]))):
        vote=unresolved(current,mask,teacher(w)).preference
        signs[vote]=signs.get(vote,0)+1
    # The universal set enters only after the answer and every control are fixed.
    all_pairs=universe()
    for row in rows.values():
        row["failures"]=errors(row["model"]["weights"],all_pairs)
        require(row["margin_evaluations"]<=BUDGET,"cost")
    return dict(mask=mask,hypotheses=count,observed=len(current),
                observations=len(block)*216,budget=BUDGET,runs=rows,
                permutations=[[list(vote),n] for vote,n in sorted(signs.items())])


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--record",action="store_true")
    args=p.parse_args()
    result=compute()
    if args.record:
        with DEST.open("xb") as f:
            f.write(pack(result))
    require(DEST.read_bytes()==pack(result),"different weight transfer")
    for name,r in result["runs"].items():
        print(name,r.get("hint"),r["model"]["weights"],len(r["updates"]),
              r["margin_evaluations"],len(r["failures"]))
    print("teacher permutations",result["permutations"])
