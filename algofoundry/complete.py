"""Reconstruct a tree score from measured ordinary values or request the next tree.

No training profiles or task files are needed for inference. The default
requires marked rank at most four. Pass --multiplier to assert the stronger
assumption and allow the learned substitutions. Neither premise can be
certified from a partial transcript.
"""
from pathlib import Path
import argparse
import json
import sys
from .distinguish import audit
from .extend import fit4
from .interaction import encode,number,require
from .laws import P,S,Y,D,Completion,choice,star
from .realize import parents,shape


TREES={f"P{i}":t for i,t in enumerate(P,1)}
TREES.update({"S3":S[1],"S4":S[2],"S5":S[3],"S6":star(6),"Y112":Y[1],"Y122":Y[2],"Y222":Y[3],"D":D})
LABELS={tuple(parents(tree)):name for name,tree in TREES.items()}


class Missing(Exception):
    def __init__(self,name,p):
        self.name=name
        self.parent=p
        super().__init__(name)


def complete(observations,*,multiplier=False,weights=Path("model"),order=None):
    """Return a JSON-compatible decision given a map of names to exact scores."""
    require(isinstance(observations,dict) and observations.keys()<=TREES.keys(),
            "expected a map of ordinary labels using "+", ".join(TREES))
    values={k:number(v) for k,v in observations.items()}
    require(order in (None,"path","fork"),"invalid order")
    names=[]
    def oracle(p):
        name=LABELS.get(tuple(p))
        require(name is not None,"unknown acquisition request")
        if name not in values:
            raise Missing(name,p)
        names.append(name)
        return values[name]
    policy=order or "path"
    if multiplier:
        rule=json.loads((weights/"law.json").read_bytes())
        if order is None:
            w=json.loads((weights/"query-order.json").read_bytes())["weights"]
            policy=lambda stats:choice(w,stats)
    result=dict(assumption="rank4+multiplier" if multiplier else "rank4",read=names)
    try:
        if multiplier:
            model,info=fit4(oracle,policy=policy,evaluator=lambda f:Completion(f,rule))
        else:
            model,info=fit4(oracle,policy=policy)
    except Missing as req:
        return dict(result,status="need",next=dict(tree=req.name,parent=req.parent))
    audit(model)
    # Even an extra value unused for fitting can refute the claimed class.
    for name,y in values.items():
        if model.response(parents(TREES[name]))!=y:
            raise ValueError("inconsistent supplied value for "+name)
    if multiplier:
        require(len(names)<=8,"expected at most eight labels with the released rule")
    by_shape={shape(t):k for k,t in TREES.items()}
    deductions=[dict(row,tree=by_shape[row["tree"]]) for row in info["deductions"]]
    return dict(result,status="fit",measurements=len(names),model=model.payload(),
                substitutions=info["predictions"],deductions=deductions)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",default="-",help="JSON object, or - for standard input")
    p.add_argument("--multiplier",action="store_true",help="assert X acts as a multiplier on the residual plane")
    p.add_argument("--weights",type=Path,default=Path("model"))
    p.add_argument("--order",choices=("path","fork"),help="override the default acquisition order")
    p.add_argument("--export",type=Path,help="save a completed algebra in a new JSON file")
    args=p.parse_args()
    try:
        data=json.load(sys.stdin) if args.input=="-" else json.loads(Path(args.input).read_bytes())
        result=complete(data,multiplier=args.multiplier,weights=args.weights,order=args.order)
        if "model" in result and args.export:
            with args.export.open("x") as f:
                f.write(json.dumps(result["model"],sort_keys=True,separators=(",",":"))+"\n")
        print(json.dumps(result,indent=2))
    except (OSError,ValueError,ZeroDivisionError) as err:
        p.error(str(err))


if __name__=="__main__":
    main()
