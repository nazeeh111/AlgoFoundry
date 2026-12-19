"""Reconstruct the cyclic obstruction, audit the search and realize circuits."""
from pathlib import Path
import json
from itertools import product
from random import Random

from .cactus import unsafe,as_matrix
from .cactus_compiler import squares,cycle_blocks,schedule,emit,compile_exact
from .experiment import write
from .evaluation import PRIMARY,WEIGHTS,SEEDS
from .matrix import Matrix,validate,synthesize
from .observer import language
from .specialize import signatures,load_table,verified_table
from .forest import pushforward
from .bridge import pullback
from verification.structures import independent,decode,labels,check_deadlock,graph_of_squares
from verification.forest import require


def signature_graph(faces):
    return [{j for j,b in enumerate(faces) if i!=j and a&b} for i,a in enumerate(faces)]


def layer_check(folder,prior):
    trials=[]
    for i,spec in enumerate(language()):
        item=json.loads((folder/f"{i:02d}.json").read_text())
        require(item["feature"]==[spec[0],list(spec[1]),spec[2]],"feature order")
        if not item["core"]:
            top={(bit,tuple(s)) for bit,s in item["layers"][0]}
            required={(0,())}|{(0,(i,)) for i in range(1,5)}
            required.update((1,(i,j)) for i in (2,3,4) for j in (i,3,4) if i<=j and j>=3)
            require(len(item["layers"])==2 and top==required,"unexpected highest layer")
            trials.append(dict(feature=spec,deadlock=0))
            return trials
        size=check_deadlock(item)
        for _,tree in item["core"]:
            t,faces=as_matrix(tree)
            blockgraph=signature_graph(faces)
            distinct,_=graph_of_squares(t.edges)
            require(set(distinct)==set(map(frozenset,faces)),"extra or missing four-cycle")
            n,forced=independent(blockgraph)
            require(forced[0]<n,"realized unsafe root missing")
            p=compile_exact(t,prior)
            require(len(p["ops"])==t.direct-n,"scheduler did not reach optimum")
        trials.append(dict(feature=spec,deadlock=size))
    raise ValueError("no sufficient feature")


def cycle_transfer(root):
    policies={"min_degree":{s:-len(s) for s in signatures()},
              "neighbor":{s:-100*len(s)+sum(s) for s in signatures()}}
    for seed in SEEDS:
        p=root/str(seed)
        for tag in ("start","dense","sparse","echo"):
            policies[f"{seed}-{tag}"]=load_table(p/(tag+".table.json"))
        for tag in ("feedback","shuffled"):
            log=json.loads((p/tag/"run.json").read_text())
            policies[f"{seed}-{tag}"]=load_table(p/tag/(log[-1]["name"]+".table.json"))
    result={}
    for name,t in policies.items():
        failures,_,rounds=unsafe(t)
        # The witness is checked by a different MIS solver without using
        # cycle messages, the score-DP's optimal cost, or a trained model.
        if not failures:
            raise ValueError("conflict with the universal obstruction")
        root_sig=min(failures,key=lambda s:failures[s][0][1])
        tree=failures[root_sig][1]
        adj,cycles=decode(tree)
        priority=[t[k] for _,k in labels(adj,cycles)]
        best,forced=independent(adj)
        require(priority[0]==max(priority) and forced[0]<best,"bad failure witness")
        result[name]=dict(unsafe_signatures=len(failures),rounds=rounds,tree=tree,
                          root=list(root_sig),best=best,forced=forced[0])
    return result


def obstruction():
    # Remove every signature except these two from the discovered closed
    # alphabet. No performance score or target data enters this step.
    keys={(2,3):0,(2,2,2):0}
    bad=unsafe(keys)[0]
    require(set(bad)==set(keys),"open pair")
    return bad[(2,3)][1]


def star(k):
    """The symbolic extension of the generated obstruction."""
    if k<1: raise ValueError("expected k >= 1")
    # Three spokes incident at the center. Each path ends in a cycle.
    def spoke():
        branch=(tuple(() for _ in range(2*k)),)
        for _ in range(2*k):
            branch=((branch,),)
        return (branch,)
    return tuple(spoke() for _ in range(3))


def witness(prior):
    t,faces=as_matrix(obstruction())
    adj=signature_graph(faces)
    best,forced=independent(adj)
    sig=[tuple(sorted(len(adj[u]) for u in a)) for a in adj]
    require(len(faces)==16 and best==7,"unexpected witness")
    # Relabel input columns to put a losing maximizer first. This is
    # adversarial by construction, and excluded from the primary score.
    priority=[prior[s] for s in sig]
    root=next(i for i in range(16) if forced[i]<best and priority[i]==max(priority))
    targets=sorted({c for r,c in faces[root]})
    labels=targets+[c for c in range(t.n) if c not in targets]
    problem=Matrix("obstruction",t.n,t.m,tuple(sorted((r,labels.index(c),0,0,0) for r,c,*_ in t.edges)))
    actions,graph=squares(problem)
    opt,restricted=independent(graph)
    selected=schedule(graph,prior,audit=True)
    exact=emit(problem,actions,selected)
    p,=synthesize([problem],"graph",weights=PRIMARY/"echo.af",width=4096,audit=True)
    require(p["trace"][0][1:3]==[0,1] and len(p["ops"])>=problem.direct-restricted[0],"not adversarial")
    require(p["trace"][0][6]==2 and p["ops"][0]==[0,1,0,0,0],"expected repeated pair")
    depends=[False]*problem.n
    for i,(a,b,*_) in enumerate(p["ops"]):
        depends.append(i==0 or depends[a] or depends[b])
    rows=[j for j,(z,*_) in enumerate(p["out"]) if depends[z]]
    require(rows==list(actions[0][2:]),"pair not committed to both rows")
    require(len(exact["ops"])==problem.direct-opt,"incorrect witness solution")
    scalar,program=pushforward(problem,exact)
    validate(problem,pullback(problem,program))
    for k in range(1,9):
        mat,parts=as_matrix(star(k))
        graph2=signature_graph(parts)
        require(len(parts)==4+12*k and len(cycle_blocks(graph2))==3,"wrong family size")
        require(sorted(map(len,cycle_blocks(graph2)))==[2*k+1]*3,"wrong cycle lengths")
        require(len(schedule(graph2,prior,audit=True))==6*k+1,"symbolic extension failed")
        require(len(compile_exact(mat,prior)["ops"])==mat.direct-(6*k+1),"circuit family")
    return dict(problem=vars(problem),faces=actions,adjacency=[sorted(x) for x in graph],
                forced=restricted,maximum=opt,direct=problem.direct,learned={k:p[k]
                for k in ["task","ops","out","inputs","trace"]},observer=exact,
                selected=selected,scalar_taps=[e[2] for e in scalar.edges],scalar_program=program)


def main():
    prior=verified_table(PRIMARY/"echo.af")
    folder=Path("results/cycles")
    folder.mkdir(parents=True,exist_ok=True)
    w=witness(prior)
    write(folder/"obstruction.json",w)
    print("matrix",w["direct"],len(w["learned"]["ops"]),len(w["observer"]["ops"]),flush=True)
    trials=layer_check(Path("results/observers"),prior)
    print("checked",sum(x["deadlock"] for x in trials),"blocked signatures",flush=True)
    checks=cycle_transfer(Path("results/forest"))
    write(folder/"audit.json",dict(features=trials,transfer=checks))
    print("checked",len(checks),"cyclic transfer failures")


if __name__=="__main__":
    main()
