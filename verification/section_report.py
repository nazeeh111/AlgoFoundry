"""Registered completion-first comparisons, independent samples and timing receipts."""
from collections import Counter
from hashlib import sha256
from math import isfinite
from pathlib import Path
from statistics import median
from fractions import Fraction as F
import argparse
import runpy

v=runpy.run_path(str(Path(__file__).with_name("section.py")))
check,read,save,hashfile=v["check"],v["read"],v["save"],v["digest"]
SEEDS,KINDS,RULES,TIMED=v["SEEDS"],v["KINDS"],v["RULES"],v["TIMED"]
FAMILIES=("forecast","block")


def combine(rows,method):
    data=Counter()
    for row in rows:
        item=row["methods"][method]
        ok=int(item["status"]=="success")
        data.update(complete=ok,spent=item["expense"],common=ok*item["expense"],
                    pairs=item["work"]["pairs"],sections=item["work"]["sections"],
                    blends=item["work"]["blends"],scans=item["work"]["projections"],
                    actions=item["work"]["decisions"],matches=item.get("matches",0),
                    distances=item.get("distances",0))
    return dict(data)


def compare(rows,left,right):
    advantage=0
    wins=losses=ties=a=b=shared=0
    for row in rows:
        x,y=(row["methods"][m] for m in (left,right))
        delta=int(x["status"]=="success")-int(y["status"]=="success")
        advantage+=delta
        if x["status"]==y["status"]=="success":
            a+=x["expense"]
            b+=y["expense"]
            shared+=1
            delta=y["expense"]-x["expense"]
        wins+=int(delta>0)
        losses+=int(delta<0)
        ties+=int(delta==0)
    return dict(wins=wins,ties=ties,losses=losses,shared=shared,left=a,right=b,
                completion_delta=advantage,better=bool(advantage>0 or (advantage==0 and a<b)))


def rank(totals,keys):
    return sorted(keys,key=lambda k:(-totals[k]["complete"],totals[k]["common"],k))


def overview(rows):
    methods=sorted(rows[0]["methods"])
    table={k:combine(rows,k) for k in methods}
    fixed=rank(table,RULES)[0]
    by_kind={}
    pairs={}
    for label in KINDS:
        results=[table[f"{label}-{s}"] for s in SEEDS]
        by_kind[label]={key:[min(u),median(u),max(u)] for key in results[0]
                        for u in [[a[key] for a in results]]}
    for label in list(KINDS)+list(RULES)+["lookahead","memory"]:
        pairs[label]=[compare(rows,f"learn-768-{s}",f"{label}-{s}" if label in KINDS else label)
                      for s in SEEDS]
    stages=[(0,256),(256,512),(512,768)]
    progress={f"{a}-{b}":[compare(rows,f"learn-{b}-{s}",f"learn-{a}-{s}")
                          for s in SEEDS] for a,b in stages}
    return dict(methods=table,by_kind=by_kind,first=rank(table,methods)[0],
                fixed=fixed,pairs=pairs,transitions=progress)


def panel(root):
    inputs=read(root/"section-panel/inputs.json")
    check(inputs["seed"]==v["FREEZE"],"wrong freeze")
    names=inputs["cases"]
    data=[read(root/"section-panel"/(name+".json")) for name in names]
    check(names==list(dict(v["tasks"]())) and all(not row["errors"] and row["bits"] is not None
                                                  for row in data),"unresolved comparison")
    result={}
    for tag in FAMILIES:
        rows=[row for row in data if row["key"].startswith(tag+"-")]
        summary=overview(rows)
        by_order={k:[row for row in rows if row["spec"]["k"]==k] for k in (5,8,11,14,17)}
        same={k:[row for row in rows if row["key"].endswith(k)] for k in ("even","unequal")}
        summary["by_order"]={k:overview(group)["methods"] for k,group in by_order.items()}
        summary["profiles"]={k:overview(group)["methods"] for k,group in same.items()}
        summary["bits"]={row["key"]:row["bits"] for row in rows}
        result[tag]=summary
        print(tag,"best fixed",summary["fixed"],"best overall",summary["first"])
        for method in RULES+("memory","lookahead","learn-768-101"):
            single=summary["methods"][method]
            print(method,*(single[k] for k in ("complete","common","spent","pairs","sections","blends")))
        for kind in KINDS:
            entry=summary["by_kind"][kind]
            print(kind,entry["complete"],entry["common"],"paired victories",
                  sum(int(z["better"]) for z in summary["pairs"][kind]))
        print("selected vs strongest fixed",summary["pairs"][summary["fixed"]][0])
    def beats(labels):
        return all(point["better"] for tag in FAMILIES for status in labels
                   for point in result[tag]["pairs"][status])
    main=beats(("learn-0","learn-256"))
    result["robust"]=main
    result["feedback"]=main and beats(("broken",))
    result["cumulative"]=main and beats(("repeat","last","flat"))
    result["monotone"]=main and all(rec["better"] for tag in FAMILIES
                                    for stage in result[tag]["transitions"].values() for rec in stage)
    result["beats_all_fixed"]=beats(RULES)
    print({k:z for k,z in result.items() if type(z) is bool})
    return result


def timing(root,tag):
    data=root/"section-timing"
    folder=root/"section-panel"
    inputs=hashfile(folder/"inputs.json")
    setup=read(data/"setup.json")
    env=setup["runtime"]
    check(setup["inputs"]==inputs and env["pools"] and all(m["threads"]==1 for m in env["pools"]),
          "runtime")
    receipt={}
    for name,spec in v["tasks"]():
        if not name.startswith(tag+"-") or spec["n"]-spec["k"]!=7 or spec["noise"]:
            continue
        sample=read(data/(name+".json"))
        check(sample["identity"]==dict(inputs=inputs,runtime=env,result=hashfile(folder/(name+".json"))),
              "timing provenance")
        expected=[]
        for j in range(3):
            expected.extend((j,m) for m in sorted(TIMED,key=lambda m:sha256(
                f"{v['FREEZE']}/{name}/clock/{j}/{m}".encode()).digest()))
        rows=sample["rows"]
        check([(r["round"],r["name"]) for r in rows]==expected and
              all(r["matched"] and r["difference"] is None and
                  0<r["search"]<=r["full"] and 0<r["search_wall"]<=r["wall"] and
                  all(isfinite(r[field]) for field in ("search","full","wall","search_wall"))
                  for r in rows),"measurement mismatch")
        outcomes=read(folder/(name+".json"))["methods"]
        receipt[name]={key:dict(done=outcomes[key]["status"]=="success",
              **{measure:median(r[measure] for r in rows if r["name"]==key)
                 for measure in ("search","full","wall","search_wall")}) for key in TIMED}
    check(len(receipt)==5,"timing cases")
    totals={key:{metric:sum(row[key][metric] for row in receipt.values() if row[key]["done"])
                 for metric in ("done","search","full","wall","search_wall")} for key in TIMED}
    best=min((z for z in RULES if totals[z]["done"]==5),key=lambda z:totals[z]["full"])
    final=totals["learn-768-101"]
    win=final["done"]==5 and final["full"]<totals[best]["full"]
    print(tag,"full CPU ms",[(k,round(totals[k]["full"]*1000,3)) for k in TIMED])
    return dict(times=totals,records=receipt,fastest_fixed=best,faster=win)


def prices(root):
    def sum_items(records):
        data=list(records)
        return {m:sum(row[m] for row in data) for m in ("cpu","elapsed")}
    source=[read(p) for p in sorted((root/"section-source-cost").glob("*.json"))]
    training=[read(p) for p in sorted((root/"section-cost").glob("*.json"))]
    check(len(source)==192 and len(training)==46,"cost files")
    panel=root/"section-eval-cost"
    logs=[read(panel/(key+".json")) for key,_ in v["tasks"]()]
    check(all(len(x["clocks"])==69 for x in logs),"methods")
    records=[read(root/"section-source"/f"{i}-{j:03}.json") for i in range(3) for j in range(64)]
    source_actions=[item for row in records for item in row["examples"]]
    cases=sum(len(r["free"]) for r in source_actions)
    return dict(collection=sum_items(source),training=sum_items(training),examples=len(source_actions),
                choices=cases,extras=cases-len(source_actions),
                censored=sum(1-z[3] for item in source_actions for z in item["work"]),
                solver=sum_items(x for row in logs for x in row["clocks"].values()),
                setup={m:sum(x["setup_"+m] for x in logs)+read(panel/"setup.json")[m]
                       for m in ("cpu","elapsed")})


def validate_calls(row,opt):
    answer=row["answer"]
    bits=answer["bits"]
    check(row["expected"]==opt["bits"] and row["match"]==(bits==opt["bits"]),
          "different MIP outcome")
    # Audit the submitted sequence of nonempty integer boxes. Matching the
    # threshold also requires the separate exact lower certificate.
    points=opt["geometry"]["vertices"]
    dims=opt["spec"]["n"]-opt["spec"]["k"]
    check(answer["reason"]=="feasible" and type(bits) is int and bits>=0,"optimizer exit")
    eligible=[]
    for a in range(bits+1):
        gain=1<<a
        if all(min(-((-x[j]*gain)//x[0]) for x in points)<=
               max((x[j]*gain)//x[0] for x in points) for j in range(1,dims+1)):
            eligible.append(a)
    calls=answer["calls"]
    check(calls and [c["bits"] for c in calls]==eligible and eligible[-1]==bits and
          all(c["status"]==2 for c in calls[:-1]) and calls[-1]["status"]==0 and
          all(c["nodes"] is None or type(c["nodes"]) is int and 0<=c["nodes"]<=2048
              for c in calls),"MIP budget or skipped box")


def milp(root):
    setup=read(root/"section-milp/setup.json")
    check(setup==dict(nodes=2048,numpy="2.5.5",scipy="1.18.1",threads=1,seed=v["FREEZE"]),
          "external solver environment")
    data={}
    for tag in FAMILIES:
        counts=Counter()
        for name,spec in v["tasks"]():
            if not name.startswith(tag+"-"):
                continue
            row=read(root/"section-milp"/(name+".json"))
            price=read(root/"section-milp-cost"/(name+".json"))
            opt=read(root/"section-panel"/(name+".json"))
            answer=row["answer"]
            validate_calls(row,opt)
            if answer["reason"]=="feasible":
                v["check_signal"](spec,dict(bits=answer["bits"],x=answer["numerator"]),
                                  F(opt["geometry"]["norm"]),answer["bits"])
            counts.update(matches=int(row["match"]),calls=len(answer["calls"]),**price)
        data[tag]=dict(counts)
    return data


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path("results"))
    parser.add_argument("--preliminary",action="store_true")
    parser.add_argument("--out",type=Path,default=Path("results/section-report.json"))
    args=parser.parse_args()
    results=panel(args.root)
    results["costs"]=prices(args.root)
    print("cost",results["costs"])
    if not args.preliminary:
        results["timing"]={t:timing(args.root,t) for t in FAMILIES}
        results["faster"]=all(r["faster"] for r in results["timing"].values())
        results["milp"]=milp(args.root)
        print("milp",results["milp"])
        save(args.out,results)
