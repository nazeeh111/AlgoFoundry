"""Verify the single preference and account for every student update independently."""
from itertools import permutations,product
from pathlib import Path
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from verification.routed import (ROOT,archive,FEATURES,check,pack,difference,
                                 errors,universe,policies,ranks)


def coefficients(edges):
    return {difference(a,b,31)[:5] for a,b in edges}


def check_cone(last,allpairs):
    # Ordered margins c-a, -c-d, e-c, c+d-e, b-d. Their inverse columns.
    basis=((-1,0,1,0,0),(0,0,-1,-1,0),(0,0,-1,0,1),(0,0,1,1,-1),(0,1,0,-1,0))
    inverse=((-1,0,0,0,0),(-1,0,-1,0,-1),(-1,1,-1,1,0),
             (-1,1,-1,1,-1),(0,1,0,0,0))
    def expand(v):
        k=tuple(sum(a*b for a,b in zip(v,f,strict=True)) for f in inverse)
        check(tuple(sum(a*b for a,b in zip(k,c,strict=True)) for c in zip(*basis,strict=True))==v,
              "failed expansion")
        return k
    source=coefficients(last)
    check(set(basis)<=source and all(min(expand(v))>=0 for v in source),"last block cone")
    missing=sorted((a,b) for a,b in allpairs if min(expand(difference(a,b,31)[:5]))<0)
    check(missing==list(product((148,212),(1,65))),"other unresolved comparison")
    check({(a&31,b&31) for a,b in missing}=={(20,1)},"more than one missing direction")
    for q in (-4,-5,-6):
        w=[q,3,-3,2,-2,0,0,0]
        check(not errors(w,last) and len(errors(w,allpairs))==(0 if q==-6 else 4),"ambiguity witness")
    print("Last block leaves exactly one projected universal comparison undecided")


def check_fit(run,pairs,initial,allpairs):
    V=sorted(coefficients(pairs))
    w=initial[:5]
    for gap,step,after in run["updates"]:
        current,diff=min((sum(a*b for a,b in zip(w,v,strict=True)),v) for v in V)
        check(current<=0 and gap==current and step==list(diff)+[0]*3,"wrong correction")
        w=[a+b for a,b in zip(w,diff,strict=True)]
        check(w+[0]*3==after,"wrong iterate")
    check(all(sum(a*b for a,b in zip(w,v,strict=True))>0 for v in V),"fit incomplete")
    total=len(V)*(len(run["updates"])+1)
    check(total==run["margin_evaluations"]<=1500 and len(V)==run["constraints"],"budget")
    policy=dict(mask=31,weights=w+[0]*3,subsets=FEATURES)
    check(pack(policy)==pack(run["model"]) and errors(policy["weights"],allpairs)==run["failures"],
          "model or performance")


def audit():
    source=archive()
    groups=policies(source)
    allpairs=universe()
    last=set().union(*groups[2].values())
    combined=last.union(*groups[0].values(),*groups[1].values())
    check(len(groups[2])==37 and len(last)==97 and len(combined)==103,"wrong inputs")
    check_cone(last,allpairs)
    seq=sorted(range(256),key=lambda m:(m.bit_count(),m))
    check(seq[163]==31 and all(ranks(m,last) is None for m in seq[:163]),"mask search")
    compressed={(a&31,b&31) for a,b in last}
    check(len(compressed)==24 and {y for _,y in compressed}-{x for x,_ in compressed}=={1,20},"sinks")
    check({(a&31,b&31) for a,b in combined}==compressed|{(20,1)},"knowledge lost")
    data=json.loads((ROOT/"transfer.json").read_bytes())
    raw=source["policies"]
    teacher=raw["three"]
    check(Path("model/routed-teacher.json").read_bytes()==pack(teacher),"teacher drift")
    check([data[k] for k in ("mask","hypotheses","observed","observations","budget")]==
          [31,164,97,37*216,1500],"wrong budget")
    controls={name:raw[name] for name in ("initial","two","three")}
    controls["quiet"]=dict(mask=255,weights=[-1]+[0]*7,subsets=FEATURES)
    controls["inverted"]=dict(mask=255,weights=[-v for v in teacher["weights"]],subsets=FEATURES)
    rows=data["runs"]
    check(set(rows)==set(controls)|{"warm","replay"},"conditions")
    for name,s in rows.items():
        initial=teacher["weights"] if name=="warm" else [0]*8
        learn=combined if name=="replay" else last
        if name in controls:
            model=controls[name]
            w=model["weights"]
            gap=w[2]+w[4]-w[0]
            pair=[] if not gap else [20,1] if gap>0 else [1,20]
            check(s["teacher"]==model and s["sinks"]==[1,20] and s["hint"]==pair,"advice")
            if pair:
                learn=learn|{tuple(pair)}
        check_fit(s,learn,initial,allpairs)
        check(bool(s["failures"])==(name not in ("three","quiet","replay")),"unexpected result")
    check(all(rows[name]["model"]==raw["final"] for name in ("three","quiet","replay")),
          "student did not reproduce the learned rule")
    # Count positions of the three nonzero entries directly. All placements
    # are equiprobable among the distinct permutations.
    counts=[0]*3
    for i,j,k in permutations(range(8),3):
        w=[0]*8
        w[i],w[j],w[k]=-2,1,-1
        gap=w[2]+w[4]-w[0]
        counts[0 if not gap else 2 if gap>0 else 1]+=1
    check(data["permutations"]==[[[],counts[0]],[[1,20],counts[1]],[[20,1],counts[2]]],
          "permutation control")
    print("Verified seven fits and",sum(counts),"teacher permutations. Ties, reversed, correct",counts)


if __name__=="__main__":
    audit()
