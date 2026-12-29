"""Falsification run with matched lookup tables and a specialized five-site formula.

Two clients of the same two-read measurement are timed, one with the frozen
universal weights and the other with a freshly topologically ranked table for
this particular instrument. All preparations are measured separately.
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
from algofoundry.routed import checked,require
from algofoundry.weighted_edge import book,forward
from bench.weighted_cost import CASES,HISTORY,inputs
from verification.routed import pack

FILE=Path("results/routed/prepared-cost.json")
REPEATS=9
APPLICATIONS=256
INSTALLS=64


def rank(table,p):
    """Lowest possible local integer ranks for this one finite alphabet."""
    outgoing={x:set() for letters in table for x in letters}
    for i in (1,3,5,7):
        for j in (0,2,4,6):
            if not i&j:
                for x in table[i]:
                    outgoing[x].update(table[j])
    scores=[0]*p
    for step in range(len(outgoing)+1):
        if not outgoing:
            return tuple(scores)
        sinks={i for i,v in outgoing.items() if not v}
        require(bool(sinks),"cycle in the finite score constraints")
        for s in sinks:
            scores[s]=step
        outgoing={i:v-sinks for i,v in outgoing.items() if i not in sinks}
    raise ValueError("cycle")


def prepare(p,policy):
    def fill(decoder):
        return tuple(decoder.table.get(x,0) for x in range(p))
    def fitted():
        return fill(checked(policy,book(p,(1,-4,-14))))
    def prior():
        return rank(book(p,(1,-4,-14)),p)
    def radial():
        u=pow(-4,-1,p)
        return tuple(min(t*u%p,-t*u%p) for t in range(p))
    def exact():
        return (0,)+(1,)*(p-1)
    return dict(two=fitted,graph=prior,three=radial,five=exact)


def execute(p,tables):
    n=2*p
    def two(table):
        def select(z):
            lo,hi=z[n-2],z[n]
            xs=[table[(b-9*a)%p] for a,b in zip(lo,hi)]
            return xs.index(max(xs))
        return select
    def three(z,table=tables["three"]):
        xs=[table[(b-9*a+14*v)%p] for a,b,v in zip(z[n-2],z[n],z[0])]
        return xs.index(max(xs))
    def five(z,table=tables["five"]):
        xs=[table[(b-9*a+4*(y-9*x)+22*v)%p] for a,b,x,y,v in
            zip(z[n-2],z[n],z[p-2],z[p],z[0])]
        return xs.index(max(xs))
    return dict(two=two(tables["two"]),graph=two(tables["graph"]),three=three,five=five)


def assess(p,channels,model,reference,measure):
    jobs=prepare(p,model)
    tables={k:f() for k,f in jobs.items()}
    source=list(inputs(p,channels))
    signature=sha256(pack(source)).hexdigest()
    require(signature==reference["inputs"] and p==reference["p"] and channels==reference["channels"],
            "different benchmark state")
    weights={i:v%p for i,v in enumerate(forward(2*p)) if v%p}
    require(weights=={0:22,p-2:p-36,p:4,2*p-2:p-9,2*p:1},"five-site identity")
    calls=execute(p,tables)
    for chosen,fn in calls.items():
        for z,y in source:
            require(fn(z)==y,"misclassified by "+chosen)
    results={}
    if measure:
        for key in calls:
            results[key]=[[],[]]
        for i in range(REPEATS):
            # Cycle the start and reverse alternate rounds.
            keys=list(calls)
            first=(i//2)%len(keys)
            keys=keys[first:]+keys[:first]
            for key in keys[::-1] if i%2 else keys:
                install=jobs[key]
                start=process_time_ns()
                for _ in range(INSTALLS):
                    value=install()
                results[key][0].append(process_time_ns()-start)
                require(value==tables[key],"different preparation")
                fn=calls[key]
                start=process_time_ns()
                for _ in range(APPLICATIONS):
                    for z,y in source:
                        require(fn(z)==y,"incorrect timed result")
                results[key][1].append(process_time_ns()-start)
    return dict(p=p,channels=channels,inputs=signature,tables=sha256(pack(tables)).hexdigest()),results


def stats(times):
    require(set(times)=={"two","graph","three","five"},"missing approach")
    data={}
    for key,(preparation,execution) in times.items():
        require(len(preparation)==len(execution)==REPEATS and all(type(x) is int and x>0
                for x in preparation+execution),"bad timing sample")
        data[key]=[round(median(preparation)/(1000*INSTALLS),3),
                   round(median(execution)/(4000*APPLICATIONS),3)]
    return data


def main():
    parser=ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--record",action="store_true")
    group.add_argument("--measure",action="store_true")
    opt=parser.parse_args()
    if opt.record:
        require(not FILE.exists(),"existing comparison")
    fresh=opt.measure or opt.record
    reference=json.loads(HISTORY.read_bytes())
    policy=json.loads(Path("model/routed.json").read_bytes())
    meta=dict(repeats=REPEATS,preparations=INSTALLS,application_groups=APPLICATIONS)
    if fresh:
        run=dict(settings=meta,arch=platform.machine(),python=platform.python_version(),cases=[])
    else:
        run=json.loads(FILE.read_bytes())
        require(pack(run["settings"])==pack(meta) and len(run["cases"])==len(CASES),"settings changed")
    for i,(p,channels) in enumerate(CASES):
        details,timing=assess(p,channels,policy,reference["observations"][i][0],fresh)
        if fresh:
            run["cases"].append([details,timing])
        else:
            expected,timing=run["cases"][i]
            require(pack(details)==pack(expected),"workload drift")
        print(2*p,channels,"setup and call, microseconds",stats(timing),flush=True)
    if opt.record:
        with FILE.open("xb") as out:
            out.write(pack(run))
        require(FILE.read_bytes()==pack(run),"timing mismatch")


if __name__=="__main__":
    main()
