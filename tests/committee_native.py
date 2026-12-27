"""Cross-check C++ pricing and every training mode on small lessons.

Run with sh tools/check-committee.sh smoke. No held-out outcomes are read.
"""
from argparse import ArgumentParser
from io import StringIO
from pathlib import Path
from random import Random
from subprocess import run
from algofoundry.committee import counters,pack
from algofoundry.trial_priority import descriptors
from algofoundry.two_attempts import require
from bench.committee_train import MODES,SIZES,selection
from verification.committee_training import audit


def test_lesson():
    rng=Random(303337)
    rows=[dict(unit=2,ranges=[[[0,0,1],[2,1,2],[4,2,1]],[[i,2,0],[4,0,2]]],
               features=dict(mean=-i,largest=i,smallest=i%2,spread=int(i>0))) for i in range(3)]
    stream=StringIO()
    print(sum(SIZES),file=stream)
    blocks=[(i,j) for i,n in enumerate(SIZES[:5]) for j in range(n)]
    blocks.extend((i,j) for j in range(SIZES[5]) for i in (6,5))
    for t,j in blocks:
        print("tiny",j,t,file=stream)
        items,solver=pack(stream,rows[:3-(j%3)],f"run/{t}/{j}")
        print(*(rng.randrange(2) for _ in items),file=stream)
        if (t,j)==(0,0):
            fit=solver
    return stream.getvalue().encode(),fit,rows


def compare_states(data,fit,rows,replay):
    text=StringIO()
    print(1<<fit.shape,file=text)
    expected=[]
    fixed=[descriptors(r) for r in rows]
    for bits in range(1<<fit.shape):
        known=[i for i in range(fit.shape) if bits&(1<<i)]
        print(0,len(known),*known,file=text)
        bad={k for k,v in fit.index.items() if v in known}
        m,g,offers,n,z=counters(fit,rows,bad)
        c=-1 if g.feature is None else next(i for i,u in enumerate(fit.cuts)
                                            if tuple(u[-2:])==(g.feature,g.threshold))
        result=[m,c,fit.actions.index(g.low),fit.actions.index(g.high),n,z,len(offers)]
        for (i,j),suffix in offers.items():
            result.extend([fit.index[i,j],*fixed[i][j],*suffix])
        expected.append(result)
    output=run([replay,"states"],input=data+text.getvalue().encode(),stdout=-1,check=True)
    for k,(line,answer) in enumerate(zip(output.stdout.splitlines(),expected,strict=True)):
        require(list(map(int,line.split()))==answer,"different state "+str(k))
    print(len(expected),"failure sets, every optimizer, count and descriptor matched")


def check_all(driver,replay):
    data,fit,rows=test_lesson()
    compare_states(data,fit,rows,replay)
    calls=0
    for mode in MODES:
        output=run([driver,mode],input=data,stdout=-1,stderr=-1,check=True)
        ledger=selection(output.stdout.decode(),mode,data)
        if mode=="fresh":
            require(ledger["stages"][5]["episodes"]==list(range(81,164,2)) and
                    ledger["stages"][6]["episodes"]==list(range(80,164,2)),"mislabelled signal")
            # Both signals have 42 groups. Giving the right total with
            # the wrong identities must fail before any pricing work.
            wrong=ledger["stages"][5]
            previous=wrong["episodes"]
            wrong["episodes"]=list(range(80,122))
            try:
                audit(ledger,data,replay,stop=6)
            except (ValueError,AssertionError,RuntimeError) as failure:
                require("different history" in str(failure),"unexpected roster guard")
            else:
                raise AssertionError("missed a misassigned month")
            wrong["episodes"]=previous
        proof=audit(ledger,data,replay)
        calls+=proof["checks"]
        print(mode,proof["checks"],"exact prices",ledger["stages"][-1]["weights"])
        if mode=="growing":
            # Keep every chosen weight and the total at the first stage
            # unchanged. A verifier of only the aggregate would accept.
            bill=ledger["stages"][0]["trials"][0][3]
            bill[0]+=1
            bill[1]-=1
            try:
                audit(ledger,data,replay,stop=1)
            except (ValueError,AssertionError,RuntimeError) as failure:
                require("different purchases" in str(failure),"unexpected guard")
            else:
                raise AssertionError("missed a changed trial")
    print(calls,"individually verified charges, corrupted split rejected")


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    for key in ("driver","replay"):
        parser.add_argument("--"+key,type=Path,required=True)
    check_all(**vars(parser.parse_args()))
