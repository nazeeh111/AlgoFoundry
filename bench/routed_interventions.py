"""Post-training diagnosis. The universal graph is available only for evaluation and compilation."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from algofoundry.routed import require
from algofoundry.routed_tree import compile_tree,execute
from bench.routed_train import discover,pack,pool
from verification.routed import ROOT,archive,universe,errors,ranks


def analyze():
    record=archive()
    groups=[[t for t in chunk if "edges" in t] for chunk in record["blocks"]]
    earlier=groups[0]+groups[1]
    last=groups[2]
    all_tasks=earlier+last
    full=set(pool(all_tasks))
    possible=universe()
    start=record["policies"]["three"]["weights"]
    def rerun(tasks):
        model,history=discover(pool(tasks),start)
        w=model["weights"]
        return [model["mask"],w,len(history),len(history[-1][2]),
                len(errors(w,full)),len(errors(w,possible))]

    r=dict(single_replay=[[t["values"],rerun(last+[t])] for t in earlier],
           remove_one=[[t["values"],rerun([u for u in all_tasks if u!=t])] for t in all_tasks])
    # Remove each distinct source comparison once, keeping the final mask fixed.
    omissions=[]
    for x,y in sorted(full):
        m=31
        model,_=discover(sorted(full-{(x,y)}),[0]*8,[m])
        bad=errors(model["weights"],possible)
        if bad:
            omissions.append([[x,y],model["weights"],bad])
    r["omissions"]=omissions
    r["tables"]=[]
    for mode,domain in (("arithmetic",full),("certified",possible)):
        for mask in (31,63,255):
            levels=ranks(mask,domain)
            require(levels is not None,"cycle")
            depth,nodes,tree=compile_tree(levels,mask)
            scores=[execute(tree,lambda j:(x>>j)&1) for x in range(256)]
            bad=sorted((x,y) for x,y in possible if scores[x]<=scores[y])
            require(all(scores[x]>scores[y] for x,y in domain),"table compilation")
            if mode=="certified":
                require(not bad,"universal tree")
            r["tables"].append(dict(source=mode,mask=mask,depth=depth,internal=nodes,
                                    levels=len(set(scores)),failures=len(bad),tree=tree))
    return r


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--record",action="store_true")
    args=p.parse_args()
    r=analyze()
    path=ROOT/"interventions.json"
    if args.record:
        with path.open("xb") as fp:
            fp.write(pack(r))
    require(path.read_bytes()==pack(r),"different analysis")
    print("Replay",r["single_replay"])
    print("Removing one task, cases that fail",[(task,summary[-1]) for task,summary in r["remove_one"] if summary[-1]])
    print("Removing one raw edge, cases that fail",[(xy,len(bad)) for xy,w,bad in r["omissions"]])
    for t in r["tables"]:
        print(t)
    print("analysis",sha256(pack(r)).hexdigest())
