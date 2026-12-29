"""Independent replay of task and comparison removals and adaptive depth bounds."""
from functools import lru_cache
from itertools import product
from pathlib import Path
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from verification.routed import (ROOT,archive,check,difference,errors,pack,policies,ranks,universe)


def separation(pairs):
    """Ignoring scores, how deep must an adaptive tree be to separate every pair?"""
    @lru_cache(None)
    def depth(edges):
        if not edges:
            return 0
        costs=[]
        for digit in range(8):
            a,b=[],[]
            for x,y in edges:
                if not (x^y)>>digit&1:
                    (a if x>>digit&1 else b).append((x,y))
            if max(len(a),len(b))<len(edges):
                costs.append(1+max(depth(tuple(a)),depth(tuple(b))))
        return min(costs)
    return depth(tuple(sorted(pairs)))


def training_subset(edges,start,exact_mask=None):
    """Independent scoring loop, retaining only distinct difference vectors."""
    if exact_mask is None:
        masks=sorted(range(256),key=lambda x:(x.bit_count(),x))
    else:
        masks=[exact_mask]
    for count,mask in enumerate(masks,1):
        if ranks(mask,edges) is None:
            continue
        v=[x if (1<<j)&mask else 0 for j,x in enumerate(start)]
        steps=sorted({difference(x,y,mask) for x,y in edges})
        for n in range(257):
            k=min(steps,key=lambda d:sum(x*y for x,y in zip(v,d,strict=True)))
            if sum(x*y for x,y in zip(v,k,strict=True))>0:
                return mask,v,count,n
            v=[x+y for x,y in zip(v,k,strict=True)]
    raise ArithmeticError("no candidate")


def validate_tree(t,domain,pairs):
    mask=t["mask"]
    def visit(branch,unused):
        if type(branch) is int:
            return 0,0
        bit,low,high=branch
        check(type(bit) is int and 0<=bit<8 and (1<<bit)&unused,"invalid test")
        left,a=visit(low,unused^(1<<bit))
        right,b=visit(high,unused^(1<<bit))
        return 1+max(left,right),1+a+b
    depth,nodes=visit(t["tree"],mask)
    def score(m):
        a=t["tree"]
        while isinstance(a,list):
            a=a[1+((m>>a[0])&1)]
        return a
    levels=ranks(mask,domain)
    check(all(score(k)==h for k,h in levels.items()),"incorrect decision tree")
    fail=sum(score(x)<=score(y) for x,y in pairs)
    check([depth,nodes,len(set(map(score,range(256)))),fail]==
          [t["depth"],t["internal"],t["levels"],t["failures"]],"wrong tree metrics")
    if t["source"]=="certified":
        check(not fail and depth==4,"adaptive optimum")


def audit():
    data=archive()
    blocks=policies(data)
    observed={k:s for b in blocks for k,s in b.items() if s}
    final={k for k in observed if max(k)==4}
    earlier=set(observed)-final
    allpairs=universe()
    full=set().union(*observed.values())
    check((len(full),len(final),len(earlier))==(103,17,5),"wrong intervention domain")
    def train(tasks):
        e=set().union(*(observed[k] for k in tasks))
        start=data["policies"]["three"]["weights"]
        m,w,c,n=training_subset(e,start)
        return [m,w,c,n,len(errors(w,full)),len(errors(w,allpairs))]

    record=json.loads((ROOT/"interventions.json").read_bytes())
    check(set(record)=={"single_replay","remove_one","omissions","tables"},"unexpected fields")
    for label,tasks in (("single_replay",earlier),("remove_one",set(observed))):
        seen=set()
        for triple,result in record[label]:
            k=tuple(triple)
            check(k in tasks and k not in seen,"unknown intervention")
            seen.add(k)
            state=train(final|{k} if label=="single_replay" else tasks-{k})
            check(pack(state)==pack(result),"different intervention")
            check((result[-1]==0)==((label=="single_replay")==(k==(3,1,1))),"lesson effect")
        check(seen==tasks,"missing trial")
    misses=[]
    for pair in sorted(full):
        _,w,_,_=training_subset(full-{pair},[0]*8,31)
        failed=errors(w,allpairs)
        if failed:
            misses.append([pair,w,failed])
    check(pack(record["omissions"])==pack(misses) and len(misses)==1 and
          misses[0][0]==(148,65) and len(misses[0][-1])==4,"unverified comparison removal")
    check([k for k,v in observed.items() if (148,65) in v]==[(3,1,1)],"duplicated cause")
    depth=separation(allpairs)
    check(depth==4,"wrong adaptive query depth")
    tables=record["tables"]
    check(len(tables)==6 and {(t["source"],t["mask"]) for t in tables}==
          set(product(("arithmetic","certified"),(31,63,255))),"tree coverage")
    for t in tables:
        validate_tree(t,full if t["source"]=="arithmetic" else allpairs,allpairs)
    print("Rebuilt 5 single replays, 22 task deletions and 103 comparison deletions")
    print("Only example (3,1,1) supplies the decisive (148,65) comparison")
    print("Adaptive depth lower bound",depth,"with",len(tables),"trees checked")


if __name__=="__main__":
    audit()
