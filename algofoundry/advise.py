"""Evaluate a learned warning on one or more proposed first moves.

Only graph incidence and the frozen weights are needed. This entry point
performs no outcome queries, test-time tuning or exact optimization.
"""
import argparse
import json
from pathlib import Path

from .selector import classify, prepare, WEIGHTS
from .fold import decode, fold
from .cactus_compiler import squares
from .matrix import Matrix
from .ranker import scalar_groups


def advise(graph, proposed, weights=None):
    if not proposed or len(set(proposed))!=len(proposed):
        raise ValueError("choose at least one distinct proposed move")
    if any(type(i)!=int for i in proposed):
        raise ValueError("moves must be integer vertex indices")
    head=json.loads(Path(weights or WEIGHTS.with_name("fold.json")).read_bytes())
    if head["architecture"]!="AF-fold-1":
        raise ValueError("expected a learned fold checkpoint")
    code=decode(head["logits"])
    if list(code)!=head["code"]:
        raise ValueError("stored action differs from the logits")
    schedule,ports=prepare(graph,proposed)
    bits=classify((schedule,ports),code[:-1])
    answer=fold(bits,code[-1])
    return dict(vertices=len(graph),moves=proposed,point_warnings=bits,
                unsafe_group=bool(answer),code=list(code),messages=len(schedule))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    choose=p.add_mutually_exclusive_group(required=True)
    choose.add_argument("--graph",type=Path,help="JSON neighbor lists in vertex order")
    choose.add_argument("--rows",type=Path,help="binary addition matrix as lists of source columns")
    choose.add_argument("--taps",type=int,nargs="+",help="univariate scalar tap positions")
    p.add_argument("--moves",type=int,nargs="+",help="vertex IDs, default all degree-two actions")
    p.add_argument("--student",action="store_true",help="select all tied moves of the frozen source rule")
    p.add_argument("--weights",type=Path,help="AF-fold-1 JSON, default model/fold.json")
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    try:
        if a.student and a.moves:
            raise ValueError("use --student or --moves")
        if a.graph:
            data=json.loads(a.graph.read_bytes())
            if type(data)!=list or any(type(row)!=list or any(type(i)!=int for i in row)
                                        or len(row)!=len(set(row)) for row in data):
                raise ValueError("invalid adjacency lists")
            graph=list(map(set,data))
        elif a.rows:
            data=json.loads(a.rows.read_bytes())
            if type(data)!=list or any(type(row)!=list or not row or
                any(type(i)!=int or i<0 for i in row) or len(row)!=len(set(row)) for row in data):
                raise ValueError("expected nonempty rows of distinct column indices")
            _,graph=squares(Matrix.sets("query",data))
        else:
            t=Matrix("query",1,1,tuple((0,0,k,0,0) for k in sorted(a.taps)))
            _,graph=scalar_groups(t)
        if a.student:
            # The initial student (setting 1338) in closed form.
            scores=[-2*len(ns)+(1+int(len(ns)==1))*sum(len(graph[v]) for v in ns) for ns in graph]
            candidates=[i for i,value in enumerate(scores) if value==max(scores)]
        else:
            candidates=a.moves or [i for i,v in enumerate(graph) if len(v)==2]
        obj=advise(graph,candidates,a.weights)
        if a.out:
            with a.out.open("x") as f:
                json.dump(obj,f,indent=2)
                f.write("\n")
        else:
            print(json.dumps(obj))
    except (ValueError,TypeError,IndexError,KeyError,OSError) as e:
        p.error(str(e))


if __name__=="__main__":
    main()
