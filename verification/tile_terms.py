"""One-at-a-time independent pricing of every submodel and order of adding terms."""
from argparse import ArgumentParser
from fractions import Fraction
from itertools import permutations
from math import factorial
from pathlib import Path
from subprocess import run
from zipfile import ZipFile
import json
import runpy

V=runpy.run_path(str(Path(__file__).with_name("tile_panel.py")))
check,token=V["check"],V["token"]


def contributions(costs,start):
    """Savings from adding terms, conditional on the starting rule."""
    indices=[k for k in range(7) if not start&(1<<k)]
    shares=[0]*7
    for order in permutations(indices):
        m=start
        for j in order:
            after=m|(1<<j)
            shares[j]+=costs[m]-costs[after]
            m=after
    exact=[Fraction(x,factorial(len(indices))) for x in shares]
    check(sum(exact)==costs[start]-costs[-1],"telescoping")
    return list(map(str,exact))


def verify(executable,prices):
    table=V["read"](prices)
    data=table["models"]
    words=table["terms"]
    check(words==V["read"]("model/committee.json") and len(words)==7 and words[2]==[0,17,2],
          "wrong terms or reference")
    check([s["mask"] for s in data]==list(range(128)),"deletion coverage")
    script=["64"]
    with ZipFile("results/tiles/study.zip") as z:
        def doc(name):
            return json.loads(z.read(name+".json"))
        cert=doc("certificate")
        main=doc("checked")
        check(token(main)==table["original"] and token(cert)==main["catalog"] and
              table["seed"]==main["seed"] and len(cert["registry"])==64,"reference")
        for k,(name,h) in enumerate(cert["registry"]):
            row=doc("catalog/"+name)
            check(token(row)==h and table["groups"][k]==name,"order")
            b=V["Batch"](row)
            script.extend(("probe "+str(k)+" 0", b.wire.rstrip(), " ".join(map(str,b.bad))))
    script.append("128")
    for i in range(128):
        active=[w for j,w in enumerate(words) if i&(1<<j)]
        script.append(" ".join(map(str,[0,0,len(active),*(s for w in active for s in w)])))
    process=run([str(executable.resolve())],input=("\n".join(script)+"\n").encode(),stdout=-1,check=True)
    rows=[]
    for j,line in zip(range(64),process.stdout.splitlines(),strict=True):
        k,n,*v=map(int,line.split())
        check(k==j and n>0 and len(v)==128 and v==[m["prices"][j] for m in data],"charge mismatch")
        for i,name in ((0,"hash"),(2,"support"),(4,"near"),(15,"remove-products"),(127,"learned")):
            check(v[i]==main["groups"][table["groups"][k]][name]["price"],"replication failure")
        rows.append(v)
    groups={}
    for tag in ("rotor","cross","rotor-regular","cross-regular","rotor-shift","cross-shift","all"):
        fam,_,part=tag.partition("-")
        use=[v for v,k in zip(rows,table["groups"],strict=True)
             if tag=="all" or (k.startswith(fam+"-") and (not part or
                              (int(k.split("-")[1])>=16)==(part=="shift")))]
        costs=list(map(sum,zip(*use,strict=True)))
        info=dict(zero=costs[0],near=costs[4],learned=costs[127],n=len(use),
                  from_zero=contributions(costs,0),from_near=contributions(costs,4),
                  remove_one=[costs[127^(1<<i)]-costs[127] for i in range(7)],
                  best=min(costs),minimizers=[i for i,v in enumerate(costs) if v==min(costs)])
        groups[tag]=info
        print(tag,info,flush=True)
    return dict(panel=table["original"],source=token(table),checked=64*128,groups=groups)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for k in ("executable","prices","out"):
        p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    V["write"](a.out,verify(a.executable,a.prices))
