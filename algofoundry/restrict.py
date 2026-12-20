"""Compute the optimum when some sum-sharing opportunities are unavailable."""
from collections import deque
from pathlib import Path
import argparse
import json

from .edits import WEIGHTS,load,states,certify
from .matrix import Matrix
from .cactus_compiler import emit


def pair(x,y):
    return (x,y) if x<y else (y,x)


def compile_forest(adjacency,forbidden=(),*,weights=WEIGHTS):
    """Return an actual circuit and a matching/cover lower bound.

    The user specifies the original forest. A disabled edge is still a term
    in each of the two rows. It cannot be used to share the pair.
    """
    n=len(adjacency)
    g=list(map(set,adjacency))
    if (not n or any(len(row)!=len(adjacency[u]) or u in row or
            any(type(v) is not int or v<0 or v>=n or u not in g[v] for v in row)
            for u,row in enumerate(g))):
        raise ValueError("expected a nonempty simple undirected forest")
    blocked=set()
    for a,b in forbidden:
        if type(a) is not int or type(b) is not int or not 0<=a<n or b not in g[a]:
            raise ValueError("missing edge")
        blocked.add(pair(a,b))
    order=[]
    parent=[]
    seen=set()
    for u in range(n):
        if u in seen:
            continue
        queue=deque([(u,-1)])
        seen.add(u)
        while queue:
            v,p=queue.popleft()
            ident=len(order)
            order.append(v)
            parent.append(p)
            for w in sorted(g[v]):
                if p>=0 and w==order[p]:
                    continue
                if w in seen:
                    raise ValueError("cycle in requested operator")
                seen.add(w)
                queue.append((w,ident))
    disabled={i for i,v in enumerate(parent) if v>=0 and pair(order[i],order[v]) in blocked}
    code=load(weights)
    if not certify(code)["exact"]:
        raise ValueError("uncertified charge model")
    bits=states(parent,code,disabled)
    charged=[code[2+z] for z in bits]
    cover=sorted(order[i] for i,q in enumerate(charged) if q)
    free=[[] for _ in order]
    for i,j in enumerate(parent):
        if j>=0 and i not in disabled and not charged[i]:
            free[j].append(order[i])
    matched=sorted(pair(order[i],min(free[i])) for i,q in enumerate(charged) if q)
    allowed={pair(u,v) for u,row in enumerate(g) for v in row}-blocked
    used={u for e in matched for u in e}
    if (len(matched)!=len(cover) or len(used)!=2*len(matched) or not set(matched)<=allowed
            or any(not set(e).intersection(cover) for e in allowed)):
        raise ValueError("matching and cover do not certify this count")
    matrix=Matrix.sets("joint",[{u}|row for u,row in enumerate(g)])
    program=emit(matrix,[(u,v,u,v) for u,v in matched],range(len(matched)))
    return dict(adjacency=list(map(sorted,g)),forbidden=sorted(blocked),code=code,
                order=order,parent=parent,bits=bits,matching=matched,cover=cover,
                direct=matrix.direct,minimum=matrix.direct-len(cover),program=program)


def lake(scale,index,diagonal):
    from .mesh import source,triangulate,dual
    cases,excluded=source(scale)
    entry=next((r for r in cases if r["id"]==index),None)
    if not entry:
        raise ValueError(dict(excluded).get(index,"unknown lake"))
    triangles=triangulate(entry["vertices"],diagonal)
    g=dual(entry["vertices"],triangles)
    return list(map(sorted,g)),dict(**entry,triangles=triangles,diagonal=diagonal)


def parse_edge(value):
    if value.count("-")!=1:
        raise argparse.ArgumentTypeError("edge format is 0-1")
    return tuple(map(int,value.split("-")))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    src=p.add_mutually_exclusive_group()
    src.add_argument("--index",type=int,default=21)
    src.add_argument("--forest",type=Path,help="JSON array of neighbor arrays")
    p.add_argument("--scale",choices=("110m","50m"),default="110m")
    p.add_argument("--diagonal",choices=("short","long"),default="short")
    p.add_argument("--disable",type=parse_edge,nargs="*",default=[])
    p.add_argument("--weights",type=Path,default=WEIGHTS)
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    try:
        if args.forest:
            g=json.loads(args.forest.read_bytes())
            info={}
        else:
            g,info=lake(args.scale,args.index,args.diagonal)
        data=compile_forest(g,args.disable,weights=args.weights)
    except (ValueError,IndexError,KeyError,TypeError) as e:
        p.error(str(e))
    if info:
        data["geometry"]=info
    if args.out:
        args.out.parent.mkdir(parents=True,exist_ok=True)
        with args.out.open("x") as out:
            json.dump(data,out,indent=2)
            out.write("\n")
        print(info.get("name","forest"),data["direct"],"direct,",data["minimum"],"optimal")
    else:
        print(json.dumps(data,indent=2))


if __name__=="__main__":
    main()
