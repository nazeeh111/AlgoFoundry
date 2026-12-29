"""A cold fit with the last arithmetic block and the earlier weights as the only data."""
from pathlib import Path
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from algofoundry.routed import features,require,SUBSETS
from algofoundry.routed_transfer import unresolved
from bench.routed_train import obstruction,pack,pool,trial

BUDGET=1500


def examples():
    return [trial((i,j,k)) for i in range(1,5) for j in range(1,5) for k in range(1,5)
            if max(i,j,k)==4]


def identify(pairs):
    """Use only the present examples to choose the representation."""
    for count,m in enumerate(sorted(range(256),key=lambda x:(x.bit_count(),x)),1):
        if not obstruction(m,pairs):
            return m,count
    raise ValueError("no acyclic mask")


def refit(current,mask,extra,initial=None,budget=BUDGET):
    """Keep a held comparison apart from the original history. Never fetch other tasks."""
    pairs=sorted(set(current)|set(extra))
    distinct={tuple(x-y for x,y in zip(features(a&mask),features(b&mask),strict=True))
              for a,b in pairs}
    w=([0]*8 if initial is None else [v if mask>>i&1 else 0 for i,v in enumerate(initial)])
    n=len(distinct)
    require(type(budget) is int and budget>=n>0,"insufficient budget")
    history=[]
    for _ in range(budget//n):
        gap,v=min((sum(k*x for k,x in zip(w,d,strict=True)),d) for d in distinct)
        if gap>0:
            model=dict(mask=mask,weights=w,subsets=list(SUBSETS))
            return dict(model=model,constraints=n,margin_evaluations=n*(len(history)+1),updates=history)
        w=[x+y for x,y in zip(w,v,strict=True)]
        history.append([gap,v,w])
    raise ValueError("margin budget exhausted")


def individual(current,mask,teacher):
    hint=unresolved(current,mask,teacher)
    extra=[hint.preference] if hint.preference else []
    result=refit(current,mask,extra)
    result.update(teacher=teacher,sinks=hint.sinks,hint=hint.preference)
    return result


def train(teacher):
    pairs=pool(examples())
    mask,_=identify(pairs)
    return individual(pairs,mask,teacher)


if __name__=="__main__":
    teacher=json.loads(Path("model/routed-teacher.json").read_bytes())
    result=train(teacher)
    sys.stdout.buffer.write(pack(result["model"]))
