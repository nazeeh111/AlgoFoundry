"""Measure prepared integer kernels. Reuse exact input states, excluding preparation.

Every method runs in one process and sees the same four inputs for an order.
Clock every pass including channel selection. Run in rotated order. Compare
simple Python kernels with the same in-memory site access. Use --measure
only for new observations. Default mode checks the recorded trace and inputs.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import process_time_ns
import json
import platform
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from algofoundry.weighted_edge import forward,prepare,require
from verification.weighted_edge import simulate,reconstruct,place
from verification.routed import pack

HISTORY=Path("results/routed/kernel-cost.json")
CASES=((43,3),(43,16),(97,3),(97,16),(251,3),(251,16))
REPS=7
METHODS=("two","three","row","evolution")
LOOPS=dict(two=128,three=128,row=8,evolution=1)


def inputs(p,channels):
    for seed in range(4):
        state=79+109*seed
        signal=[]
        for t in range(2*p+1):
            state=(state*1664525+1013904223)%(1<<32)
            signal.append(place(channels,(state>>10)%channels,(-2,-1,1,2)[state>>30]))
        z=reconstruct(signal,(2,2,9))
        answer=next(i for i,v in enumerate(signal[-1]) if v)
        yield z,answer


def programs(p,channels,policy):
    n=2*p
    decoder=prepare(p,policy)
    weights=decoder.decoder.table
    u=-pow(4,-1,p)%p
    row=[(j,a%p) for j,a in enumerate(forward(n)) if a%p]
    def two(z):
        lo,hi=z[n-2],z[n]
        values=[weights.get((y-9*x)%p,0) for x,y in zip(lo,hi)]
        return values.index(max(values))
    def three(z):
        start,lo,hi=z[0],z[n-2],z[n]
        vals=[((y-9*x+14*a)*u)%p for a,x,y in zip(start,lo,hi)]
        distances=[min(v,p-v) for v in vals]
        return distances.index(max(distances))
    def summed(z):
        result=[0]*channels
        for j,a in row:
            for k,v in enumerate(z[j]):
                result[k]+=a*v
        return next(k for k,x in enumerate(result) if x%p)
    def evolution(z):
        current=z
        while len(current)>1:
            current=[tuple((9*x+2*y+v)%p for x,y,v in zip(left,middle,right))
                     for left,middle,right in zip([(0,)*channels]+current,current,current[1:])]
        return next(k for k,x in enumerate(current[0]) if x)
    return dict(two=two,three=three,row=summed,evolution=evolution),len(row),decoder


def case(p,channels,policy,measure):
    examples=list(inputs(p,channels))
    calls,taps,decoder=programs(p,channels,policy)
    duration={key:[] for key in METHODS}
    for z,y in examples:
        require(decoder.select(z.__getitem__)==y,"different public program")
        for key in METHODS:
            require(calls[key](z)==y,"failed reference "+key)
    # The first input also undergoes an unreduced exact time evolution.
    actual=simulate(examples[0][0],(2,2,9))
    require(actual[-1][examples[0][1]]!=0 and all(sum(bool(x) for x in v)==1 and
            max(map(abs,v))<=2 for v in actual),"promise")
    sizes=[max(abs(v).bit_length() for row in z for v in row) for z,y in examples]
    if measure:
        for r in range(REPS):
            first=r%len(METHODS)
            for key in METHODS[first:]+METHODS[:first]:
                fn=calls[key]
                start=process_time_ns()
                for _ in range(LOOPS[key]):
                    for z,y in examples:
                        require(fn(z)==y,"timed answer differs")
                duration[key].append(process_time_ns()-start)
    return dict(p=p,channels=channels,maximum_bits=sizes,row_taps=taps,
                inputs=sha256(pack(examples)).hexdigest()),duration


def report(item,trace):
    p=item["p"]
    require(set(trace)==set(METHODS),"missing timing")
    med={}
    for key in METHODS:
        times=trace[key]
        require(len(times)==REPS and all(type(v) is int and v>0 for v in times),"bad timing")
        med[key]=round(median(times)/(4*LOOPS[key]*1000),3)
    print("steps",2*p,"channels",item["channels"],"row reads",item["row_taps"],
          "median process microseconds per input",med,flush=True)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--record",action="store_true")
    mode.add_argument("--measure",action="store_true")
    args=parser.parse_args()
    fresh=args.measure or args.record
    if args.record:
        require(not HISTORY.exists(),"existing observations")
    policy=json.loads(Path("model/routed.json").read_bytes())
    if fresh:
        run=dict(python=platform.python_version(),arch=platform.machine(),loops=LOOPS,
                 repeats=REPS,observations=[])
    else:
        run=json.loads(HISTORY.read_bytes())
        require(run["loops"]==LOOPS and run["repeats"]==REPS and
                len(run["observations"])==len(CASES),"different experiment")
    for i,(p,d) in enumerate(CASES):
        case_data,timing=case(p,d,policy,fresh)
        if fresh:
            run["observations"].append([case_data,timing])
        else:
            expected,timing=run["observations"][i]
            require(pack(case_data)==pack(expected),"different inputs")
        report(case_data,timing)
    if args.record:
        with HISTORY.open("xb") as out:
            out.write(pack(run))
        require(HISTORY.read_bytes()==pack(run),"unverified observations")
