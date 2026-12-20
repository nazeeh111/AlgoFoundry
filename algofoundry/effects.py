"""All edge interactions of a tree program from a single input forest."""
from pathlib import Path
import argparse
import json
from .interaction import Algebra,encode,histogram,require


def evaluate(data,weights):
    model=Algebra.load(weights)
    require(isinstance(data,dict) and set(data)<= {"parent","marked","weights"} and
            isinstance(data.get("parent"),list),"expected parent array and optional marked, weights")
    p=data["parent"]
    marks=data.get("marked",[])
    require(isinstance(marks,list) and isinstance(data.get("weights",[]),list),"expected arrays")
    base=model.response(p)
    effect=model.response(p,marks)
    singles,rows=model.rows(p,data.get("weights"))
    result=dict(total=encode(base),marked_response=encode(effect),single=encode(singles),product=encode(rows))
    if model==Algebra.load("model/interaction.json"):
        unit=rows if "weights" not in data else model.rows(p)[1]
        result["pair_counts"]=histogram(singles,unit,p)
        result["additions"]=2*sum(u>=0 for u in p)-base
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,default=Path("examples/interactions.json"))
    parser.add_argument("--model",type=Path,default=Path("model/interaction.json"))
    args=parser.parse_args()
    print(json.dumps(evaluate(json.loads(args.input.read_bytes()),args.model),indent=2))
