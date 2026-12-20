"""Active integer scan induction from box counts, with no graph interface."""
from collections import Counter
from hashlib import sha256
from itertools import combinations,combinations_with_replacement
from pathlib import Path
from random import Random
from time import perf_counter,process_time
import argparse
import json
import numpy as np
from .scan import check,catalog,encode,run

PLAN="1f5baf8ee9c2f1931c0c3f07d10a2f669280df7f"


def write(path,data):
    with path.open("x") as f:
        f.write(json.dumps(data,sort_keys=True,separators=(",",":"))+"\n")


def pool(n):
    pairs={}
    for size in n:
        items=list(combinations_with_replacement(range(5),size))
        for x in items:
            for y in items:
                if x==y:
                    continue
                key=tuple(x.count(j)-y.count(j) for j in range(5))
                # Shared boxes carry no information. Keep one smallest example.
                pairs.setdefault(key,(x,y))
    return pairs


def count_examples(boxes):
    """The teacher never sees a hypothesis. Inspect actual subsets."""
    def count(side,k):
        return sum(1 for box in side for _ in combinations(range(box),k))
    ledger=[]
    for k in range(5):
        parts=[count(s,k) for s in boxes]
        ledger.append(parts)
        if parts[0]!=parts[1]:
            return k,ledger
    raise AssertionError("identical box multisets")


def votes(programs,inputs):
    """Batch an exact integer interpreter. The table is shared by controls.

    The scalar update has magnitude at most 4|h|+4|x|+1. Across a
    length-five triangle it is bounded by 5*9**15, within int64.
    """
    check(all(len(x)==5 and max(map(abs,x))<=4 for x in inputs),"bound on training arrays")
    matrix=np.full((len(inputs),len(programs)),5,dtype=np.uint8)
    data=np.asarray(inputs,dtype=np.int64)
    for direction in (-1,1):
        indices=np.asarray([i for i,(_,d) in enumerate(programs) if d==direction])
        w=np.asarray([programs[i][0] for i in indices],dtype=np.int64)
        for start in range(0,len(inputs),48):
            block=data[start:start+48,::direction]
            row,program=np.indices((len(block),len(indices))).reshape(2,-1)
            state=block[row]
            for j in range(5):
                a,b,c,d,e,f,g=w[program].T
                h=np.zeros(len(row),dtype=np.int64)
                out=[]
                for x in state.T:
                    h=a*h+b*x+c*np.abs(h)+d*np.abs(x)+e*np.abs(h+x)+f*np.abs(h-x)+g*(h==x)
                    out.append(h)
                done=h!=0
                matrix[start+row[done],indices[program[done]]]=j
                if j==4 or np.all(done):
                    break
                state=np.stack(out[:-1],axis=1)[~done]
                row=row[~done]
                program=program[~done]
    for i in range(0,len(inputs),max(1,len(inputs)//25)):
        for k in range(0,len(programs),123):
            j=run(programs[k],inputs[i])
            check(matrix[i,k]==(5 if j is None else j),"batch interpreter")
    return matrix


def snapshot(weights,programs):
    ids=np.flatnonzero(weights).tolist()
    packed=np.packbits(weights,bitorder="little").tobytes().hex()
    return dict(count=len(ids),mask=packed,choice=encode(programs[ids[0]]) if ids else None)


def train(phases,pairs,index,table,programs,strategy):
    weights=np.ones(len(programs),dtype=np.uint8)
    records=[]
    usage=Counter()
    marks=[]
    for title,inputs in phases:
        ids=[index[s] for s in inputs]
        start=len(records)
        while True:
            kept=np.flatnonzero(weights)
            active=table[np.ix_(ids,kept)]
            # These are learner predictions only. No oracle response is
            # evaluated before a selected input enters the transcript.
            n=len(kept)
            choice=None
            if strategy=="active":
                squares=sum((active==b).sum(axis=1,dtype=np.int64)**2 for b in range(6))
                i=int(np.argmin(squares))
                usage["votes"]+=len(ids)*n
                if squares[i]<n*n:
                    choice=i
            else:
                for i,row in enumerate(active):
                    usage["votes"]+=n
                    if row.min()!=row.max():
                        choice=i
                        break
            if choice is None:
                break
            selected=inputs[choice]
            label,ledger=count_examples(pairs[selected])
            row=table[index[selected]]
            counts=np.bincount(row[kept],minlength=6).tolist()
            weights&=(row==label)
            check(weights.any(),"empty survivor space")
            usage.update(dict(profiles=1,queries=len(ledger)))
            records.append(dict(phase=title,input=selected,boxes=pairs[selected],label=label,
                                votes=counts,observations=ledger,after=snapshot(weights,programs)))
        marks.append(dict(phase=title,profiles=len(records)-start,after=snapshot(weights,programs)))
    return dict(history=records,phases=marks,cost=usage)


def shuffled(log,index,table,programs):
    rng=Random(int(sha256((PLAN+"/shuffle").encode()).hexdigest(),16))
    records=log["history"]
    labels=[x["label"] for x in records]
    rng.shuffle(labels)
    weights=np.ones(len(programs),dtype=np.uint8)
    output=[]
    for r,y in zip(records,labels):
        weights&=table[index[r["input"]]]==y
        output.append(dict(input=r["input"],label=y,after=snapshot(weights,programs)))
    return output


def fit(out,cost):
    begin,clock=process_time(),perf_counter()
    out.mkdir(parents=True,exist_ok=False)
    programs=catalog()
    check(len(programs)==4374,"program count")
    one=pool([1])
    many=pool([2,3,4])
    pairs={**many,**one}
    inputs=sorted(pairs)
    print("unlabelled vectors",len(one),len(many),len(inputs),flush=True)
    idx={s:i for i,s in enumerate(inputs)}
    table=votes(programs,inputs)
    stage=process_time()
    print("materialized",table.size,"predictions. CPU",stage-begin,flush=True)
    report=dict(plan=PLAN,initial=snapshot(np.ones(len(programs),dtype=np.uint8),programs),
                pool_sizes=[len(one),len(many)],shared_predictions=table.size,
                prediction_digest=sha256(table.tobytes()).hexdigest(),rows={})
    phases=[("single",sorted(one)),("multiple",sorted(many))]
    for name in ("active","fixed","large","cold","repeat"):
        scheme=phases
        if name=="large":
            scheme=[(key,sorted(xs,key=lambda s:(-sum(i*abs(x) for i,x in enumerate(s)),s)))
                    for key,xs in phases]
        if name=="cold":
            scheme=phases[1:]
        if name=="repeat":
            scheme=[phases[0],("again",phases[0][1])]
        log=train(scheme,pairs,idx,table,programs,"active" if name in ("active","cold","repeat") else "ordered")
        report["rows"][name]=log
        print(name,log["cost"],[(m["after"]["count"],m["after"]["choice"]) for m in log["phases"]],flush=True)
    report["shuffled"]=shuffled(report["rows"]["active"],idx,table,programs)
    report["shuffled_count"]=report["shuffled"][-1]["after"]["count"]
    print("shuffled",report["shuffled_count"],flush=True)
    chosen=report["rows"]["active"]["phases"][-1]["after"]["choice"]
    write(out/"scan.json",chosen)
    write(out/"training.json",report)
    if cost:
        write(cost,dict(cpu=process_time()-begin,elapsed=perf_counter()-clock,materialize_cpu=stage-begin))


if __name__=="__main__":
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--out",type=Path,default=Path("build/scan"))
    arg.add_argument("--cost",type=Path)
    a=arg.parse_args()
    fit(a.out,a.cost)
