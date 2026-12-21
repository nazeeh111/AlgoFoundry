"""Recover a sample or an exterior quantity with a certified dyadic filter.

Readings are listed in increasing site order. A missing value is omitted.
The requested degree is an assumption about the clean signal.
"""
from argparse import ArgumentParser
from fractions import Fraction as F
from pathlib import Path
import json
import sys

from .round_space import Request,exchange
from .envelope import Envelope,bits
from .envelope_fast import construct
from .feedback import geometry,construct as certify
from .rounding import frame,proposal
from .scan import check
from .scan_search import save

METHODS=("minimum","guaranteed","cube","conditional")


def design(spec,method="minimum"):
    """Return a checked proof and a compact description of the construction."""
    check(method in METHODS,"unknown construction")
    opt=exchange(spec)
    if method in ("minimum","conditional"):
        from .round_model import Actor
        learned=Actor.load()
        base=frame(opt)

        def attempt(C):
            return proposal(opt,base,C,learned)
    if method=="minimum":
        from .round_exact import certificate,polytope,threshold
        from verification.round_proof import verify
        region=polytope(opt)
        result=threshold(region,fast=attempt)
        check(result["status"]=="success",
              "minimum unresolved at the work limit. Try --method guaranteed for a sufficient depth")
        proof=certificate(opt,region,result)
        nodes=verify(proof)
        return proof,dict(minimum=True,via=result["via"],lower_nodes=nodes,
                          proposals=result["proposals"],sections=result["work"]["sections"])
    from verification.envelope import verify
    env=Envelope.from_optimum(opt)
    if method=="conditional":
        squared=env.every_squared()
        depth=bits(squared,True)
        result=dict(squared=str(squared),bits=depth,**attempt(1<<depth))
        label="every"
    else:
        plan=construct(env,"savings")
        result=certify(env,plan,corners=method=="cube")
        label="cube-savings" if method=="cube" else "savings"
    data=dict(geometry=geometry(env),methods={label:result})
    verify(data)
    return data,dict(minimum=False,via=method,order=result["order"])


def summarize(spec,proof,route,values=None):
    item=proof if route["minimum"] else next(iter(proof["methods"].values()))
    C=1<<item["bits"]
    x=item["x"]
    real=F((proof if route["minimum"] else proof["geometry"])["real"])
    cost=F(spec.test(x,C),C)
    check(cost<=real*(1+F(spec.tolerance)),"noise violation")
    out=dict(sites=spec.sites,bits=item["bits"],gain=C,numerator=x,real_minimum=str(real),
             noise_bound=str(cost),relative_excess=str(cost/real-1),**route)
    if values is not None:
        check(len(values)==len(x),"list one reading per site, omitting the missing value")
        out["value"]=str(sum(F(v)*w for v,w in zip(values,x,strict=True))/C)
    return out


def main(argv=None):
    p=ArgumentParser(description=__doc__)
    p.add_argument("--samples",type=int,required=True,help="number of observed readings")
    p.add_argument("--degree",type=int,required=True)
    kinds=p.add_mutually_exclusive_group(required=True)
    kinds.add_argument("--missing",type=int,metavar="P",help="recover missing site P")
    kinds.add_argument("--change",type=int,metavar="D",help="f(-D) minus f(1-D)")
    kinds.add_argument("--forecast",action="store_true",help="f(-1)")
    kinds.add_argument("--block",action="store_true",help="sum at sites -1, -2, -3")
    kinds.add_argument("--derivative",action="store_true",help="degree k derivative, times (-1)^k")
    p.add_argument("--method",choices=METHODS,default="minimum",
                   help="minimum uses a learned proposal and exact slicing. The others certify upper bounds")
    p.add_argument("--tolerance",default="1/100",help="positive allowed excess over real optimum")
    p.add_argument("--noise",type=int,nargs="+",help="positive integer error bounds per observed site")
    p.add_argument("--input",nargs="+",metavar="X",help="apply the result to integer or rational data")
    p.add_argument("--proof",type=Path,help="write a new independently verifiable JSON file")
    a=p.parse_args(argv)
    try:
        if a.missing is not None:
            family,offset="missing",a.missing
        elif a.change is not None:
            family,offset="change",a.change
        else:
            family,offset=("block" if a.block else "forecast" if a.forecast else "derivative"),0
        size=a.samples-a.degree-1
        check(size>0,"need at least degree + 2 observed readings")
        check(family!="missing" or 1<=offset<=size,
              "missing site must be between 1 and the number of free coefficients")
        check(family!="change" or offset>=1,"the change offset must be positive")
        check(not a.input or len(a.input)==a.samples,"supply exactly --samples observed values")
        values=None if a.input is None else tuple(map(F,a.input))
        spec=Request(family,a.degree,size,offset,tuple(a.noise or ()),a.tolerance)
        proof,route=design(spec,a.method)
        answer=summarize(spec,proof,route,values)
        if a.proof:
            a.proof.parent.mkdir(exist_ok=True,parents=True)
            save(a.proof,proof)
            print("Check with python3 -I verification/"+("round_proof" if route["minimum"]
                  else "envelope")+".py",a.proof,file=sys.stderr)
        print(json.dumps(answer,indent=2))
    except (ValueError,ZeroDivisionError,OSError) as exc:
        p.error(str(exc))


if __name__=="__main__":
    main()
