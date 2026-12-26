"""Verify actual query batches using only the redacted starting log and the plans."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import runpy

f=runpy.run_path(str(Path(__file__).with_name("five.py")))
check=f["check"]


def check_run(root,mode,rows):
    report=json.loads((root/(mode+".json")).read_bytes())
    models={r["task"]:f["Restricted"](r) for r in rows}
    check(report["mode"]==mode and report["arms"]==640 and report["start"]==1683,"run header")
    total=0
    for j,batch in enumerate(report["history"]):
        plan=json.loads((root/f"{mode}-plan-{j}.json").read_bytes())
        check(plan=={k:v for k,v in batch.items() if k!="observed"} and
              batch["previous"]==total and batch["plan"],"batch metadata")
        for (name,code),v in zip(batch["plan"],batch["observed"],strict=True):
            t=models[name]
            p=tuple(map(int,code))
            check(p not in t.allowed and type(v["success"]) is bool,"repeated or invalid label")
            t.allowed[p]=v["success"]
            obs=t.trial(p)
            check(obs["coords"]==v["coords"] and obs["cost"]==v["cost"],"wrong trial")
            total+=1
    check(total==report["extra"],"wrong extra query count")
    groups=[]
    for case in models.values():
        for p in case.allowed:
            case.trial(p)
        groups.append(list(f["helper"]["boxes"](case,case.allowed,f["A"],f["B"])))
        case.sealed=True
    summary,shape,records=f["audit"]["correct"](groups,None)
    expected=[[v[k] for k in ("loss","chosen","counts","omitted_loss")] for v in records]
    check(report["fits"]==expected and len(records)==640,"reported fits")
    prices=sum(len(t.seen) for t in models.values())
    check(prices==1683+total,"hidden observations")
    return dict(prices=prices,summary=summary,partition=shape,extra=total)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data",type=Path,default=Path("results/influence/starting.json"))
    p.add_argument("--root",type=Path,default=Path("results/design/plans"))
    p.add_argument("--mode",required=True,choices=["lex","next","reversed","fitted"])
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    raw=args.data.read_bytes()
    check(sha256(raw).hexdigest()==f["DIGEST"],"different starting log")
    report=check_run(args.root,args.mode,json.loads(raw))
    print(args.mode,report["prices"],"distinct observations",report["partition"])
    if args.out:
        with args.out.open("x") as fp:
            json.dump(report,fp,separators=(",",":"),sort_keys=True)
            fp.write("\n")
