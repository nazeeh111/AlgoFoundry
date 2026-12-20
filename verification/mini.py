"""Certificate for the 32-filter run. No training or solver imports."""
from collections import Counter
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import json
import runpy
import sys

V=runpy.run_path(str(Path(__file__).with_name("contrast.py")))
A=V["A"]
E=V["E"]
Q=A["queries"]
read=E["read"]
check=E["check"]
FAMILY={(1,2),(3,2)}


def topology(g):
    links,rings=Q["links"](g)
    return Q["canon"](links,{x:len(near)+1 for x,near in rings.items()})


def verify(root):
    inputs=read(root/"inputs.json")
    enc=V["ENC"]
    grammar=V["MACHINES"]
    check(len(inputs)==32,"corpus size")
    all_outputs=[]
    profiles=[]
    for mask,case in enumerate(inputs):
        check(case["mask"]==mask,"input order")
        matrix=case["rows"]
        n=1+max(max(x) for x in matrix)
        m=len(matrix)
        payload=dict(n=n,m=m,name="cycle-blocks",edges=[[i,j,0,0,0] for i,row in enumerate(matrix) for j in row])
        h=sha256(json.dumps(payload,separators=(",",":"),sort_keys=True).encode()).hexdigest()
        g=Q["from_rows"](matrix,h)
        taps=case["taps"]
        def lift(k,x):
            return (2*k*k+1)*x+x*x
        stride=2*lift(n,n-1)+1
        check(taps==sorted(stride*lift(m,i)+lift(n,j) for i,row in enumerate(matrix) for j in row),"filter")
        from_taps=A["sel"]["pair"]["graph"](taps)
        expected=Q["canon"]([(x,y,5+((mask>>i)&1)) for i,(x,y) in enumerate(A["topology"](2,"chain"))],
                            {i:19 for i in range(2,6)})
        check(topology(g)==expected==topology(from_taps),"skeleton from repeated differences")
        check(case["proposals"]==[v for v,ns in enumerate(g) if sorted(len(g[j]) for j in ns)==[2,3]],
              "proposal extraction")
        _,rings=Q["links"](g)
        full=A["direct"](g,case["proposals"],rings)
        hist=[]
        votes=[]
        for a,f,u in enc:
            table=[E["unary"](u,q) for q in E["ASSOC"][f]]
            counts=tuple(full[a*32+table[0]*16+table[1]*8+table[2]*4+u])
            hist.append(counts)
            votes.extend(V["outputs"](counts))
        profiles.append(hist)
        all_outputs.append(votes)
    def score(pairs):
        return [sum(column[u]!=column[v] for u,v in pairs) for column in zip(*all_outputs)]
    def indices(arr):
        return [v==max(arr) for v in arr]
    def trans(arr):
        return sorted({grammar[j][1:3] for j,v in enumerate(arr) if v})
    cases=read(root/"rounds.json")
    counts=read(root/"charges.json")
    pairs=[[i,j] for i,j in combinations(range(32),2) if i.bit_count()==j.bit_count()]
    first=score(pairs)
    check(pairs==cases["pairs"] and len(pairs)==110 and first==cases["scores"] and
          max(first)==56 and first.count(56)==32 and set(trans(indices(first)))=={(0,2),(5,2)},"first search")
    expected=[[i,j] for i,j in pairs if i%2==j%2]
    for winner in (grammar[i] for i,b in enumerate(indices(first)) if b):
        h=enc.index(winner[:3])
        check([[i,j] for i,j in pairs if profiles[i][h]==profiles[j][h]]==expected,
              "insufficient hidden histogram")
    next_scores=score(expected)
    check(len(expected)==54 and max(next_scores)==8 and next_scores.count(8)==96 and
          trans(next_scores)==sorted(FAMILY),"second search")
    for seed in E["SEEDS"]:
        records=cases["runs"][str(seed)]
        check(records["scores"]==next_scores and records["eligible"]==expected,"retained set")
        check(records["positive"]==list(map(list,trans(next_scores))) and
              records["best"]==list(map(list,trans(indices(next_scores)))),"projection")
        for mode,array in [("first",first),("second",next_scores)]:
            log=records[mode]
            V["check_updates"](log,indices(array))
            check(log["history"][0]["match"],"untrained source choice")
        trial=counts[str(seed)]
        t=trial["trial"]
        code=tuple(records["second"]["versions"][-1]["code"][1:3])
        check(code in FAMILY and t["transition"]==list(code),"transferred transition")
        check(trial["charge"]["versions"][0]["logits"][:2]==
              records["second"]["versions"][-1]["logits"][1:3],"copied weights")
        # Known one-edge gain on three sites, no supplied intermediate labels.
        scores={j:E["fold_model"](c,(((),),)) for j,c in enumerate(E["CODES"]) if c[:2]==code}
        check(sorted(scores.values())==[0,1,2,3],"unique charges")
        step,=t["path"]
        check(step["shape"]=="((()))" and step["answer"]==step["truth"]==1 and
              step["survivors"]==[j for j,v in scores.items() if v==1],"one-cost query")
        check(E["fitting"](trial["charge"],seed,t["path"],code)[-1] and trial["certificate"]["exact"],
              "transfer failed")
    check(read(root/"selected.json")==counts["101"]["charge"]["versions"][-1],"export")
    # Test both the positive witness and the result of relaxing the aggregate.
    different=[a!=b for a,b in zip(all_outputs[6],all_outputs[10])]
    check(sum(different)==96 and set(trans(different))==FAMILY,"one discriminating pair")
    z=enc.index((0,2,2))
    check([profiles[i][z] for i in (7,11)]==[(6,0,4,8),(8,0,2,8)],"counting counterexample")
    check(all_outputs[7][96*z:96*z+96]==all_outputs[11][96*z:96*z+96],"full counts vs bit readout")
    print("32 filters from raw taps and rows, 110 to 54 pairs, 96 separating programs for masks 6 and 10.")
    print("All 5 trajectories, universal transitions, scalar calibrations and a counting counterexample verified.")


if __name__=="__main__":
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path("results/mini"))
