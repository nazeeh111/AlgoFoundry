"""Check positive certificates or disprove optimality with no training code.

Only Python's standard library is required. This checker does not compute
the bottleneck fixed point or use the neural or contraction engines.
"""
from itertools import product
import json
from pathlib import Path


def require(test,msg):
    if not test:
        raise ValueError(msg)


def table(path):
    s={tuple(k):v for k,v in json.loads(Path(path).read_text())}
    require(len(s)==70 and all(type(v) is int for v in s.values()),"expected complete table")
    return s


def check_yes(scores,proof):
    b={(p,d,m):value for p,d,m,value in proof["values"]}
    require(len(b)==32 and all(type(x) is int for x in b.values()),"bad dimension")
    # Independently enumerate ordered children, including duplicates, rather
    # than using the producer's multisets, fixed point or sentinel.
    leaves=roots=0
    for d in range(1,5):
        for config in product(range(8),repeat=d):
            degree=[z//2+1 for z in config]
            priority=scores[tuple(sorted(degree))]
            msgs=[z%2 for z in config]
            child=[b[d,q,m] for q,m in zip(degree,msgs)]
            if sum(msgs)>=2:
                require(max(child)>priority,"possible losing root")
                roots+=1
            # Slot zero represents the parent. Ignore its bit.
            value=b[degree[0],d,int(not any(msgs[1:]))]
            require(value<=max([priority]+child[1:]),"invalid branch inequality")
            leaves+=1
    return leaves,roots


def independent_count(graph,alive):
    """Independent verifier for forests via isolated vertices and leaves."""
    alive=set(alive)
    best=0
    while alive:
        for v in sorted(alive):
            others=graph[v]&alive
            if len(others)<=1:
                alive.remove(v)
                alive.difference_update(others)
                best+=1
                break
        else:
            raise ValueError("expected forest")
    return best


def check_no(scores,proof):
    parent=proof["parents"]
    require(parent[0]==-1,"bad root")
    adj={i:set() for i in range(len(parent))}
    for i,p in enumerate(parent[1:],1):
        require(0<=p<i,"bad parent")
        adj[i].add(p)
        adj[p].add(i)
    require(max(map(len,adj.values()))<=4,"degree")
    priority=[scores[tuple(sorted(len(adj[u]) for u in adj[v]))] for v in adj]
    require(max(priority)==priority[0],"root would not be selected")
    best=independent_count(adj,adj)
    root=1+independent_count(adj,set(adj)-{0}-adj[0])
    require(root<best,"root is safe")
    if "optimal_size" in proof:
        require(best==proof["optimal_size"] and root==proof["forced"][0],"wrong regret")
    return best,root


def check(scores,proof):
    return check_yes(scores,proof) if proof["safe"] else check_no(scores,proof)


def verify(directory):
    directory=Path(directory)
    seen={}
    for file in sorted(directory.rglob("*.proof.json")):
        record=json.loads(file.read_text())
        tab=table(file.with_name(file.name.replace(".proof.json",".table.json")))
        check(tab,record)
        seen[file.relative_to(directory).as_posix()]=record["safe"]
    require(seen,"no certificates")
    return seen


if __name__=="__main__":
    import sys
    seen=verify(sys.argv[1] if len(sys.argv)>1 else "results/forest")
    print(len(seen),"verified proof objects,",sum(seen.values()),"universal passes")
