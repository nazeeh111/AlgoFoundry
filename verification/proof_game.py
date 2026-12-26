"""Check the minimax value before the verifier is known.

The archived library audit certifies the optimal responses at upper
corners. Independently collect all proof reductions of the two fixed
orders. For the dual bound, optimize the weighted cost of two scenarios
simultaneously by prefix DP, with no restriction to the two candidates.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
import runpy
import numpy as np

v=runpy.run_path(str(Path(__file__).with_name("library.py")))
read,raw,check,Library,INDEX,ALL=(v[k] for k in ("read","raw","check","Library","INDEX","ALL"))


def parts(program,sample,lib):
    changes=Counter()
    base=0
    for x,hit in sample:
        access=program["prefix"]+(program["low"] if x[program["test"]]<=program["cut"] else program["high"])
        mask=0
        for i in access:
            mask|=1<<i
            base+=1
            if mask==ALL:
                break
            accepted={j for j in hit if lib.support[j]|mask==mask}
            if accepted&lib.fixed:
                break
            if accepted:
                changes[tuple(sorted(accepted))]+=1
    return dict(base=base,reductions=[[list(q),n] for q,n in sorted(changes.items())])


def weighted(first,rows,sets,weights):
    """Shortest arrival cost at the full set across every cutoff gap.
    Each subset stores two vectors of already charged reads. At each
    edge pay for all paths unresolved before acquiring the new sensor.
    """
    n=len(rows)
    values=sorted((x[first],j) for j,(x,s) in enumerate(rows))
    order=[k for val,k in values]
    before=[k for k in range(n-1) if values[k][0]<values[k+1][0]]
    start=1<<first
    state={}
    for m in range(start,ALL+1):
        if not m&start:
            continue
        if m==start:
            left=np.array(before,dtype=np.int64)+1
            charge=np.stack([left,n-left])*sum(weights)
        else:
            charge=np.minimum.reduce([state[m^(1<<j)] for j in INDEX if j!=first and m>>j&1])
        if m!=ALL:
            bill=np.zeros(n,dtype=np.int64)
            for solved,w in zip(sets,weights,strict=True):
                # Bytes are path bits. A root not yet settled incurs the next charge.
                unpack=np.unpackbits(np.frombuffer(solved[m].to_bytes((n+7)//8,"little"),np.uint8),
                                     bitorder="little",count=n)
                bill+=w*(1-unpack.astype(np.int64))
            prefix=bill[order].cumsum()[before]
            charge[0]+=prefix
            charge[1]+=bill.sum()-prefix
        state[m]=charge
    return int(state[ALL].sum(axis=0).min())


def audit(data):
    mapping=read(Path("results/program-map.json"))
    cert=read(Path("results/program-map-check.json"))["history"]
    history=mapping["samples"]["history"]
    lib=Library(mapping["rules"])
    samples=lib.samples()["history"]
    U,V,L=0,51,52
    check([{i:t for i,t in enumerate(lib.rows[k]) if t} for k in (U,V,L)]==[
          {11:91,12:-66},{2:41,11:100,12:-91},{3:-91,11:50,12:66}],"different optional tests")
    a=read(Path("model/read-order.json"))
    b=history["solves"][0]["fit"]["adaptive"]
    check(data["actions"]==[a,b] and a!=b,"fixed plans")
    # A prefix saving is not necessarily a distinct acceptance.
    # Count the distinct source records separately from the terms.
    immediate=sum(U in accepted for x,accepted in samples)
    check(immediate==531,"one-read record count")
    terms=[parts(actor,samples,lib) for actor in (a,b)]
    check(terms==data["reductions"],"unrecorded changes")
    # Check the derivation of stable winners, not just their costs.
    def branches(node):
        return set() if "test" not in node else {node["test"]}|branches(node["absent"])|branches(node["present"])
    check(branches(history["root"])=={U,V,L} and all(set(s)<={U,V,L}
          for t in terms for s,_ in t["reductions"]),"another proof matters")
    outcomes=[]
    for size in range(4):
        for active in combinations((U,V,L),size):
            leaves=[t for t in cert["leaves"] if set(t["required"])<=set(active)
                    and not set(t["disabled"])&set(active)]
            check(len(leaves)==1,"unstable region")
            j=leaves[0]["fit"]
            r=cert["certificates"][j]
            use_b=U in active and L in active
            selected=b if use_b else a
            check(history["solves"][j]["fit"]["adaptive"]==selected and r["roots"]==selected["prefix"],
                  "first decision")
            charge=[item["base"]-sum(w for group,w in item["reductions"]
                                     if set(group)&set(active)) for item in terms]
            formula=4666-2*int(V in active)-int(U in active and V not in active)
            check(charge==[formula,formula+1030-531*int(U in active)-529*int(L in active)]
                  and min(charge)==r["loss"]==formula-30*use_b,"wrong ablation equation")
            outcomes.append(dict(proofs=list(active),regret=[c-r["loss"] for c in charge]))
    check(data["payoff"]==outcomes,"regret by region")
    p=F(data["p_second"])
    check(0<=p<=1,"not a distribution")
    attained=max((1-p)*a+p*b for row in outcomes for a,b in [row["regret"]])
    # The full menu optimizes cheaply enough to rule out every
    # other first read. Even the second reading is forced.
    full=cert["certificates"][0]
    check(full["seconds"]["11"]==[[2],[3]] and full["limit"]==4635
          and full["costs"]=={"2":4664,"3":4850,"11":4634}
          and full["delayed"]>=4908 and min(s for j,s in enumerate(full["first"])
          if j not in (2,3,11))>4800,"full-menu exclusions")
    # For a deterministic policy with first 2 the full-menu loss is
    # >=4664. With first 11 the original library alone costs >=5630.
    originals=lib.subset(samples,lib.fixed)
    old_starts,_=v["first_bounds"](v["stage"](originals),len(samples))
    check(old_starts[11]==5630 and max(t["regret"][0] for t in outcomes)==30,"pure strategy")
    check(data["environments"]==[[],[U,L]] and data["mass"]==[3,103],"dual support")
    pair=lib.subset(samples,lib.fixed|{U,L})
    solved=[v["stage"](rows) for rows in (originals,pair)]
    minima=[weighted(j,samples,solved,data["mass"]) for j in (2,11)]
    check(minima==[494493,494493] and min(minima)<4800*106,"weighted response")
    witness=data["unrestricted_response"]
    actual=sum(w*v["cost"](witness["policy"],r) for w,r in zip(data["mass"],(originals,pair)))
    check(actual==witness["total"]==min(minima),"dual witness")
    best=3*4666+103*4635
    check(data["hindsight"]==best and attained==F(min(minima)-best,106)==F(data["worst"]),"duality gap")
    return dict(accepted_immediately=immediate,original_first_11=old_starts[11],responses=minima,hindsight=best,deterministic=30,
                randomized=str(attained),p_second=str(p),checked_subsets=2**len(lib.extra))


if __name__=="__main__":
    arg=ArgumentParser(description=__doc__)
    arg.add_argument("--game",type=Path,default=Path("results/proof-game.json"))
    arg.add_argument("--out",type=Path,required=True)
    p=arg.parse_args()
    results=audit(read(p.game))
    print(results,flush=True)
    with p.out.open("xb") as file:
        file.write(raw(results))
