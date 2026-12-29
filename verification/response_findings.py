"""Check the report table and case-level diagnosis after the frozen experiment."""
from collections import Counter
from csv import DictReader
from pathlib import Path
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from verification.response_oracle import archive,insist

ROOT=Path("results/response-test")


def check():
    panel=archive(ROOT/"panel.zlib",mb=32)
    flags=json.loads((ROOT/"decisions.json").read_bytes())
    insist(len(panel)==256 and len(flags["flags"])==9 and not any(flags["flags"].values()),"decisions")
    insist(len({s[4] for s,p in panel})==256 and all(s[3]==0 for s,p in panel),"fresh inputs")
    full,changes=Counter(),{}
    proof_gap=[]
    differ=Counter()
    for spec,versions in panel:
        for cap_index,case in enumerate(versions):
            initial,free,optimum,floor,table,runs=case
            costs={t:v for t,lower,v,p,u in table}
            full.update(policies=len(runs),
                        purchases=sum(len(a)+len(b) for a,b,_ in runs.values()),
                        specs=len({tuple(v) for _,_,programs in runs.values() for v in programs}|{tuple(free)}))
            for mode,(observed,proof,programs) in runs.items():
                for path,program in zip((observed[:1],observed,proof),programs,strict=True):
                    insist(program[0]==min([free[0]]+[costs[t] for t in path]),(spec[0],mode))
            if cap_index:
                continue
            x=runs["final"]
            first,four=x[2][0][0],x[2][1][0]
            full.update(live=len(table),active=int(bool(table)),free_improved=int(free[0]<initial),
                        improvable=int(optimum<free[0]),first_optimum=int(first==optimum<free[0]),
                        fourth_optimum=int(four==optimum<free[0]),first_gain=int(first<free[0]),
                        mandatory=sum(lower<optimum for t,lower,*_ in table))
            for name in ("pooled","reverse","initial","paths","shift"):
                other=runs[name]
                delta=first-other[2][0][0]
                differ[name,"choice"]+=x[0][:1]!=other[0][:1]
                differ[name,"program"]+=x[2][0]!=other[2][0]
                differ[name,"spent"]+=max(0,delta)
                differ[name,"saved"]+=max(0,-delta)
                if name=="paths" and delta:
                    changes[spec[0]]=(delta,four,other[2][1][0])
            if len(x[1])!=floor:
                proof_gap.append((spec[0],x[0],x[1],runs["initial"][1]))
    insist(full==dict(policies=8448,purchases=217007,specs=579,live=6229,active=214,
                      free_improved=34,improvable=51,first_optimum=32,fourth_optimum=42,
                      first_gain=40,mandatory=5601),"coverage and cost")
    insist(differ["pooled","choice"]==2 and differ["pooled","program"]==0 and
            differ["reverse","choice"]==5 and differ["reverse","program"]==1,"refits")
    insist(differ["paths","choice"]==55 and differ["paths","spent"]==35 and
            differ["paths","saved"]==4 and len(changes)==9,"lost gains")
    insist(differ["shift","saved"]==28 and differ["shift","spent"]==35,"paired shift")
    insist({k:v for k,v in changes.items() if k.startswith("layers")}==
            {"layers-00":(12,14,14),"layers-06":(9,6,6),"layers-29":(6,33,33),
             "layers-52":(-3,18,18)},"layer reversals")
    insist(proof_gap==[("series-20",[44,33,22,23],[44,54],[54])],"proof exception")
    print(dict(full))
    print("Final minus second, followed by both four-purchase costs",changes)

    with (ROOT/"comparison.csv").open() as stream:
        fixed=[r for r in DictReader(stream) if r["stratum"]=="fixed"]
    insist(len(fixed)==22,"methods")
    lines=[]
    for r in sorted(fixed,key=lambda r:int(r["after_one"])):
        mode=r["method"]
        paired=flags["pairs"]["fixed"].get(mode)
        comparison="—" if paired is None else " / ".join(map(str,paired["after_one"]))
        lines.append("| "+" | ".join([mode,*[r[key] for key in
            ("after_one","after_four","first_hits","four_hits","paid_four","proof_cost")],comparison])+" |")
    report=Path("docs/response-results.md").read_text()
    insist("\n".join(lines) in report,"report table differs")
    print("Verified all 22 rows of the fixed-cap table and the reported diagnostics")


if __name__=="__main__":
    check()
