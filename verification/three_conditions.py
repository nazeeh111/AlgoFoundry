"""A jointly impossible triple of individually and pairwise satisfiable readings."""
from fractions import Fraction as F
from pathlib import Path
import json
import runpy

support=runpy.run_path(str(Path(__file__).with_name("remaining.py")))
reader=support["reader"]
signals=support["signals"]
check=signals["check"]
dot=signals["dot"]
SOURCE=Path("results/marginal-panel/surface-04-08-shift.json")
OTHER="0001100"
POLICY=[(1,(1,196,1,10)),(41,(178,1,1,10))]
WITNESSES = {
    3: [(5,(1,25,1,20)),(1,(723,1,1,20))],
    4: [(52,(1,1,13,10)),(1,(1,1,259,10)),(11,(1,19,1,10))],
    5: [(1,(1,1,1,4))],
}


def evaluate(source=SOURCE):
    doc=json.loads(source.read_bytes())["reference"]["proof"]
    check(not doc["spec"]["noise"] and F(doc["spec"]["tolerance"])==F(1,100),"profile")
    count=signals["verify"](doc)
    M,goal,b,cols=signals["system"](doc["spec"])
    H=list(zip(*cols))
    mean,cov=reader["geometry"](doc,b,H)
    order,axes=reader["pivots"](mean,cov)
    C=1<<doc["bits"]
    slack=F(doc["real"])*C/100
    tilt=list(map(F,doc["dual"]))
    def values(y):
        return [C*a+dot(h,y) for h,a in zip(H,b,strict=True)]
    traces={p:[] for p in ("0000000",OTHER)}
    active={():{}}
    for i,j in enumerate(order[:-1]):
        future=[[dot(h,v)/slack for v in axes[i+1:]] for h in H]
        next_layer={}
        for path,fixed in active.items():
            state=reader["apply"](mean,cov,fixed)
            near=round(state[j])
            selected=[p for p in traces if p.startswith("".join(map(str,path)))]
            pair=[]
            for c,choice in enumerate((near,near+(1 if state[j]>=near else -1))):
                after={**fixed,j:choice}
                next_layer[path+(c,)]=after
                if selected:
                    m=reader["apply"](mean,cov,after)
                    pair.append(reader["row_inputs"](
                        [z/slack for z in values(m)],tilt,future,m,order[i+1:]))
            for p in selected:
                traces[p].append(pair)
        active=next_layer
    good={}
    for path,fixed in active.items():
        x=values(list(map(round,reader["apply"](mean,cov,fixed))))
        check([dot(row,x) for row in M]==[v*C for v in goal],"response")
        if sum(map(abs,x))<=101*slack:
            good["".join(map(str,path))]=sum(map(abs,x))
    check(good=={"0000000":496,OTHER:496} and len(active)==128,"successful leaves")
    threshold=F(5,support["S"])
    comparisons=traces["0000000"]
    alternate=[(1-2*int(c))*(threshold-support["advantage"](pair,POLICY))
               for c,pair in zip(OTHER,traces[OTHER],strict=True)]
    check(min(alternate)>F(7,1000),"other path not realized")
    margins={}
    for omit,atoms in WITNESSES.items():
        outcomes=[threshold-support["advantage"](pair,atoms) for pair in comparisons]
        check([j+1 for j,u in enumerate(outcomes) if u<0]==[omit],"wrong omitted decision")
        margins[str(omit)]=str(min(u for i,u in enumerate(outcomes,1) if i!=omit))
    triple=support["conflict"]([(mult,pair[1],pair[0])
                            for mult,pair in zip((4,3,11),comparisons[2:5],strict=True)])
    check(F(triple["normalized_maximum"])+threshold<-F(14,10000),"weak separation")
    return dict(case=source.stem,nodes=count,depth=doc["bits"],valid=good,
                charged=128,margins=margins,upper=triple,
                other=dict(path=OTHER,law=POLICY,margin=str(min(alternate))))


if __name__=="__main__":
    print(json.dumps(evaluate(),sort_keys=True,separators=(",",":")))
