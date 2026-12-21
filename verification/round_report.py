"""Apply the frozen comparison criteria to verified proposals and solves.

Only --preliminary accepts partial inputs. It cannot produce a report file.
Use the original clock ledgers when replaying the archived report.
"""
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from math import factorial,isfinite
from pathlib import Path
from statistics import median
import argparse
import json
import runpy

HERE=Path(__file__).parent
proof=runpy.run_path(str(HERE/"round_proof.py"))
check=proof["check"]
SEED="d7a63e2e9641610fda544484c55970792035a026"
SEEDS=(101,211,307,401,503)
FAMILIES=("change","missing")
STAGES=(0,96,192,288)
CHOSEN="learn-288-101"
JOINT="joint-288-101"
FIXED=("first","smallest","largest","easiest","exposed","tournament","penalty","worst","minimax",
       "mean","nearest","quadratic","quadratic-first","quadratic-exposed","damped","no-dual",
       "no-shift","plain-weight")
RAW=("raw-smallest","raw-tournament","raw-learn-0-101","raw-learn-288-101")
DEFER=("defer-first","defer-smallest","defer-tournament","defer-learn-288-101")
SIMPLE=FIXED+RAW+DEFER+("short-0","short-1","short-2","memory")
SEARCH=("uniform","initial","middle","final","short","tournament","random","portfolio")
RUNS=("corner","mrv-span","section","initial","final","short","tournament","quadratic","joint","defer")


def read(p):
    return json.loads(p.read_bytes())


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def positive(*clocks):
    check(all(isfinite(v) and v>=0 for v in clocks),"bad clock")


def pairs(A,B):
    n=len(A)
    both=sum(a and b for a,b in zip(A,B,strict=True))
    a,b=sum(A),sum(B)
    return dict(left=a,right=b,wins=a-both,losses=b-both,both=both,neither=n-a-b+both,delta=a-b)


def table(data,fn):
    counts={}
    for name in data:
        for key in fn(name):
            counts.setdefault(str(key),[]).append(name)
    return counts


def parts(cases):
    def groups(name):
        tag,k,s,profile=name.split("-")
        k,s=int(k),int(s)
        yield "all"
        yield profile
        yield f"k={k}"
        yield f"s={s}"
        yield ("outside" if k>19 or s==8 else "inside")
        if k>19:
            yield "new-degree"
        if s==8:
            yield "new-dimension"
        if k>19 and s==8:
            yield "both-new"
    return table(cases,groups)


def switches(A,labels):
    scores={i:sum(x) for i,x in A.items()}
    comparisons={name:pairs(A[CHOSEN],A[name]) for name in sorted(A) if name!=CHOSEN}
    probes={}
    for s in SEEDS:
        final=f"learn-288-{s}"
        aux=f"joint-288-{s}"
        stream=[f"learn-{k}-{s}" for k in STAGES]
        actions={
            "transfer":[(final,x) for x in stream[:2]],
            "feedback":[(final,f"broken-{s}")],
            "accumulation":[(final,f"{i}-{s}") for i in ("repeat","last","flat","reverse")],
            "monotone":list(zip(stream[1:],stream[:-1])),
            "superior":[(final,x) for x in (*SIMPLE,f"evolve-{s}",f"linear-{s}")],
            "joint":[(aux,x) for x in (final,f"blank-288-{s}",f"shuffled-288-{s}")]}
        probes[str(s)]={test:[dict(a=i,b=j,**pairs(A[i],A[j])) for i,j in kinds]
                       for test,kinds in actions.items()}
    groups={}
    for family in ("learn","joint"):
        groups[family]=[[scores[f"{family}-{step}-{i}"] for i in SEEDS] for step in STAGES]
    passes={kind:sum(all(p["delta"]>0 for p in record[kind]) for record in probes.values())
            for kind in probes["101"]}
    paired={i:pairs(A[JOINT],A[i]) for i in sorted(SIMPLE+(CHOSEN,"blank-288-101","shuffled-288-101"))}
    return dict(n=len(labels),scores=scores,paired=comparisons,joint_pairs=paired,per_seed=probes,
                isolated_wins=passes,curves=groups,
                best={k:sorted([i for i in names if scores[i]==max(scores[j] for j in names)])
                      for k,names in (("fixed",FIXED),("simple",SIMPLE),("all",scores))})


def summarize(rows,methods,prices):
    result={}
    for family in FAMILIES:
        cases=[k for k in rows if k.startswith(family+"-")]
        if not cases:
            continue
        correct={m:[rows[k]["methods"].get(m,{}).get("success",False) for k in cases] for m in methods}
        evidence=switches(correct,cases)
        cuts={}
        for group,keys in parts(cases).items():
            sub={m:sum(rows[k]["methods"].get(m,{}).get("success",False) for k in keys) for m in methods}
            cuts[group]=dict(n=len(keys),success=sub)
        evidence["groups"]=cuts
        resolved=[k for k in cases if rows[k]["threshold"]["bits"] is not None]
        evidence["unresolved"]=[k for k in cases if k not in resolved]
        evidence["all_fail"]=[k for k in resolved if not any(x["success"] for x in rows[k]["methods"].values())]
        evidence["all_work"]=[k for k in resolved if all(x["success"] for x in rows[k]["methods"].values())]
        evidence["any"]=len(resolved)-len(evidence["all_fail"])
        memory=Counter()
        for k in resolved:
            v=rows[k]["methods"]["memory"]
            s=rows[k]["spec"]["size"]
            memory.update(queries=s*(s+1)//2-1,distances=v["distances"],matches=v["matches"],
                          pair_features=s*(s+1)*(s-1)//3)
        evidence["memory"]=dict(memory)
        evidence["reference"]=dict(
            bits=dict(sorted(Counter(str(rows[k]["threshold"]["bits"]) for k in resolved).items())),
            nodes=sum(rows[k]["threshold"]["nodes"] for k in resolved),
            attempts=sum(len(rows[k]["threshold"]["trials"]) for k in cases),
            stops=sum(r["status"]!="success" for k in cases for r in rows[k]["threshold"]["trials"].values()),
            simple=sum(rows[k]["geometry"]["simple"] for k in cases))
        if prices:
            for k in cases:
                check(set(prices[k]["actors"])==set(rows[k]["methods"]),"single clock match")
            def user_clock(tag):
                entries=[prices[k]["actors"][tag] for k in resolved]
                cpu=[p["cpu"] for p in entries]
                wall=[p["wall"] for p in entries]
                positive(*cpu,*wall)
                return dict(cpu=sum(cpu),median_cpu=median(cpu),wall=sum(wall))
            evidence["actors"]={m:user_clock(m) for m in methods}
            evidence["setup"]={p:sum(prices[k][p] for k in cases)
                  for p in ("input_cpu","reference_cpu","input_wall","reference_wall")}
        result[family]=evidence
    return result


def gate(table):
    check(set(table)==set(FAMILIES),"need both families")
    count={k:sum(d["isolated_wins"][k] for d in table.values())
           for k in table["change"]["isolated_wins"]}
    resolved=not any(d["unresolved"] for d in table.values())
    strict={k:resolved and n==10 for k,n in count.items()}
    strict["feedback"]&=strict["transfer"]
    strict["accumulation"]&=strict["feedback"]
    return dict(isolated_seed_family_wins=count,decisions=strict)


def source(root):
    clocks={}
    for name,n in (("round-source-cost",192),("round-fit-cost",66),("round-joint-cost",16),
                   ("round-pilots/stage-cost",8)):
        values=[read(p) for p in sorted((root/name).glob("*.json")) if p.name!="inputs.json"]
        check(len(values)==n,"collection count "+name)
        clocks[name]=dict(cpu=sum(t["cpu"] for t in values),wall=sum(t["elapsed"] for t in values))
    for name in ("round-short-cost","round-pilots/diagnostic-cost","round-pilots/short-cost"):
        env=read(root/(name+".json"))
        clocks[name]=dict(cpu=env["cpu"],wall=env["elapsed"])
    smoke=[float(line.split()[-1]) for line in
           (root/"round-pilots/smoke-cost.txt").read_text().splitlines()[1:]]
    check(len(smoke)==3,"smoke runs")
    clocks["smoke"]=dict(cpu=sum(smoke),wall=None)
    rows=[read(p) for p in sorted((root/"round-source").glob("*.json")) if p.name!="inputs.json"]
    check(len(rows)==192,"training count")
    hours=Counter()
    for row in rows:
        check(row["spec"]["family"]=="derivative","training family")
        hours["calibration"]+=len(row["calibration"])
        for e in row["episodes"]:
            y=e["trace"]
            n=row["spec"]["size"]
            check(sum(b for a,b in y["orders"])==factorial(n),"missing orders")
            hours.update(episodes=1,orders=factorial(n),states=sum(y["states"]),
                         outcomes=len(y["outcomes"]),actions=e["edges"],
                         informative=int(y["root"] is not None and y["root"]>=0))
    workloads={}
    for folder in ("round-fit","round-joint"):
        for path in sorted((root/folder).glob("*.json")):
            if path.stem in ("inputs","flags"):
                continue
            f=read(path)
            mult=8 if f["mode"]=="evolve" else 1
            actions=sum(x[-2] for x in f["history"])*mult
            episodes=sum(x[-1] for x in f["history"])*mult
            check(actions==f["actions"] and episodes==f["episodes"] and len(f["history"])*mult==288,
                  "fit workload "+path.stem)
            workloads[path.stem]=dict(actions=actions,episodes=episodes,updates=len(f["history"]),
                                       cpu=read(root/(folder+"-cost")/path.name)["cpu"])
    check(len(workloads)==80,"fit count")
    return dict(experiments=dict(hours),fits=workloads,timing=clocks,
                reported_cpu=sum(v["cpu"] for v in clocks.values()))


def search_records(base,panel,seed,cases,timing=False):
    trials,folder=(("round-timing","round-time-cost") if timing else ("round-agents","round-agent-cost"))
    data=read(base/trials/"inputs.json")
    check(data==read(base/folder/"inputs.json") and data["timing"] is timing and
          data["panel"]==digest(panel/"inputs.json") and data["seed"]==seed and
          data["budget"]==8 and tuple(data["agents"])==SEARCH and tuple(data["timed"])==RUNS and
          set(data["cases"])==set(cases),"search configuration")
    found={}
    costs={}
    for key in cases:
        file=key+".json"
        obj=read(base/trials/file)
        t=read(base/folder/file)
        raw=digest(panel/file)
        check(obj["ref"]==data["cases"][key]==t["ref"]==raw and obj["key"]==t["key"]==key and
              obj["bits"]==t["bits"]==cases[key]["threshold"]["bits"],"search identity")
        found[key]=obj["rows"]
        costs[key]=t["measurements"]
    return found,costs


def agents(base,panel,rows):
    q,clocks=search_records(base,panel,SEED,rows)
    report={}
    for tag in FAMILIES:
        cases=[k for k in q if k.startswith(tag+"-")]
        live=[k for k in cases if q[k]]
        check(all(len(q[k][m]["history"])==8 for k in live for m in SEARCH),"search budget")
        results={}
        for m in SEARCH:
            histories=[q[k][m]["history"] for k in live]
            summaries=dict(proposals=len(histories)*8,nodes=sum(q[k][m]["nodes"] for k in live),
                           cpu=sum(clocks[k][m]["cpu"] for k in live),
                           wall=sum(clocks[k][m]["wall"] for k in live),
                           orders=sum(len({tuple(x["order"]) for x in p}) for p in histories),
                           distinct=sum(len({tuple(x["coords"]) for x in p}) for p in histories))
            positive(summaries["cpu"],summaries["wall"])
            check(m=="portfolio" or summaries["orders"]==summaries["proposals"],"duplicate order")
            summaries["repeats"]=summaries["proposals"]-summaries["distinct"]
            results[m]=summaries
        cuts={}
        for n in (1,2,4,8):
            A={m:[any(x["success"] for x in q[k][m]["history"][:n]) if q[k] else False
                  for k in cases] for m in SEARCH}
            cuts[str(n)]=dict(hits={m:sum(v) for m,v in A.items()},
                              paired={m:pairs(A["final"],v) for m,v in A.items() if m!="final"})
        report[tag]=dict(grids=len(cases),budget=cuts,effort=results,
                         inclusive_cpu=sum(clocks[k]["inclusive"]["cpu"] for k in live),
                         inclusive_wall=sum(clocks[k]["inclusive"]["wall"] for k in live),
                         advantage=len(cases)==len(live) and all(
                             r["delta"]>0 for r in cuts["8"]["paired"].values()))
    report["advantage"]=all(r["advantage"] for r in report.values())
    return report


def timing(root,panel,rows):
    selected={k:t for k,t in rows.items() if k.endswith("-07-standard")}
    check(len(selected)==14,"timing subset")
    runs,measure=search_records(root,panel,SEED,selected,True)
    all_cpu=all_wall=0.
    audit={}
    for key,methods in runs.items():
        if selected[key]["threshold"]["bits"] is None:
            check(not methods and not measure[key],"unresolved clock entry")
            continue
        ref=selected[key]["threshold"]["proof"]
        check(set(methods)==set(RUNS),"timing method list")
        expected=[(r,m) for r in range(3) for m in sorted(RUNS,
                  key=lambda z:sha256(f"{SEED}/timed/{key}/{r}/{z}".encode()).digest())]
        check(expected==[(t["repeat"],t["label"]) for t in measure[key]],"clock order")
        audit[key]={}
        for label,s in methods.items():
            if s["status"]=="success":
                check(s["bits"]==ref["bits"],"timed threshold")
                proof["verify"](dict(ref,x=s["x"]))
            else:
                check(s["bits"] is None and s["status"] in ("cap","bits"),"timed search result")
            records=[t for t in measure[key] if t["label"]==label]
            for r in records:
                positive(r["cpu"],r["elapsed"],r["continuation_cpu"],r["continuation_wall"])
                all_cpu+=r["cpu"]
                all_wall+=r["elapsed"]
            audit[key][label]=dict(cpu=median(r["cpu"] for r in records),
                wall=median(r["elapsed"] for r in records),
                cpu_after_setup=median(r["continuation_cpu"] for r in records),
                complete=s["status"]=="success",early=s.get("via")=="proposal",
                attempts=len(s["proposals"]),sections=s["work"]["sections"])
    result={}
    for family in FAMILIES:
        keys=[k for k in selected if k.startswith(family+"-")]
        confirmed=[k for k in keys if k in audit]
        common=[k for k in confirmed if all(z["complete"] for z in audit[k].values())]
        table={}
        for label in RUNS:
            table[label]={k:sum(audit[f][label][k] for f in common) for k in
                          ("cpu","wall","cpu_after_setup","sections")}
            table[label].update({k:sum(audit[f][label][k] for f in confirmed)
                                  for k in ("complete","early","attempts")})
        direct=("corner","mrv-span","section","tournament","quadratic","defer")
        def wins(m):
            x,y=table["final"],table[m]
            if x["complete"]!=y["complete"]:
                return x["complete"]>y["complete"]
            return x["cpu"]<y["cpu"]
        advantage=table["final"]["complete"]==len(keys) and all(wins(m) for m in direct)
        result[family]=dict(grids=len(keys),common=len(common),methods=table,advantage=advantage)
    result["advantage"]=all(result[tag]["advantage"] for tag in FAMILIES)
    result["per_case"]=audit
    result["charged"]=dict(cpu=all_cpu,wall=all_wall,attempts=30*len(audit))
    return result


def numerical(root,panel,rows):
    nums=root/"round-milp"
    costs=root/"round-milp-cost"
    data=read(nums/"inputs.json")
    check(data==read(costs/"inputs.json") and data["seed"]==SEED and data["cap"]==2048 and
          data["threads"]==1 and data["inputs"]==digest(panel/"inputs.json") and
          set(data["cases"])==set(rows),"solver configuration")
    result={}
    for tag in FAMILIES:
        cases=[k for k in rows if k.startswith(tag+"-")]
        summary=Counter()
        status=Counter()
        failed={}
        for key in cases:
            file=key+".json"
            item=read(nums/file)
            t=read(costs/file)
            row=rows[key]
            expected=row["threshold"]["bits"]
            check(item["key"]==key and item["expected"]==expected and
                  item["ref"]==digest(panel/file)==data["cases"][key],"solver input")
            r=item["answer"]
            calls=r["calls"]
            check([c["bits"] for c in calls]==sorted(set(c["bits"] for c in calls)),
                  "solver gain sequence")
            if "x" in r:
                spec=row["spec"]
                sites,goal=proof["response"](spec)
                x=r["x"]
                gain=1<<r["attempt"]
                check(all(type(q) is int for q in x) and r["attempt"]==calls[-1]["bits"],
                      "numerical witness")
                proof["legal"](x,sites,goal,gain)
                w=spec["noise"] or [1]*len(x)
                passed=proof["dot"](map(abs,x),w)<=F(row["limit"])*gain
                check(passed==(r["status"]=="feasible") and
                      r["bits"]==(r["attempt"] if passed else None),"numerical verification")
            else:
                check(r["bits"] is None and r["status"] not in ("feasible","bad candidate"),
                      "missing candidate")
            check(item["match"] is (expected is not None and r["bits"]==expected),"solver match")
            if not item["match"]:
                failed[key]=dict(bits=r["bits"],expected=expected,status=r["status"])
            positive(t["cpu"],t["wall"],t["setup"])
            status[r["status"]]+=1
            summary.update(cases=1,matches=int(item["match"]),calls=len(calls),
                           cpu=t["cpu"],wall=t["wall"],setup_cpu=t["setup"],
                           nodes=sum(v["nodes"] or 0 for v in calls))
        result[tag]=dict(summary,status=dict(status),discrepancies=failed)
    return result


def show(records):
    for tag,r in records.items():
        print(tag,r["n"],"resolved",r["n"]-len(r["unresolved"]),"all fail",len(r["all_fail"]))
        print("  primary",r["curves"]["learn"],"joint",r["curves"]["joint"])
        print("  fixed",r["best"]["fixed"],"all",r["best"]["all"])
        print("  scores",{k:r["scores"][k] for k in (CHOSEN,JOINT,"first","tournament",
              "smallest","penalty","memory","short-2","defer-tournament")})
        print("  criteria",r["isolated_wins"])


def run(root,out,preliminary):
    panel=root/"round-panel"
    manifest=read(panel/"inputs.json")
    check(manifest["seed"]==SEED and len(manifest["methods"])==140 and
          len(set(manifest["cases"]))==210 and not manifest["fixture"],"wrong trial")
    check(all(digest(Path(path))==hashval for path,hashval in manifest["files"].items()),
          "frozen source identity")
    keys=manifest["cases"]
    if preliminary:
        check(out is None,"cannot save preliminary results")
        keys=[k for k in keys if (panel/(k+".json")).exists()]
    else:
        check(out is not None,"report path required")
    rows={k:read(panel/(k+".json")) for k in keys}
    clocks=root/"round-eval-cost"
    prices={k:read(clocks/(k+".json")) for k in keys} if not preliminary else {}
    single=summarize(rows,manifest["methods"],prices)
    show(single)
    if preliminary:
        return
    setup=read(clocks/"setup.json")
    check(setup["manifest"]==digest(panel/"inputs.json"),"setup cost")
    data=source(root)
    audit=read(root/"round-audit.json")
    oracle=read(root/"round-oracle.json")
    check(oracle["seed"]==audit["seed"]==SEED and set(oracle["records"])==set(audit["records"])==
          set(keys),"independent replay")
    for key,row in rows.items():
        r=audit["records"][key]
        control=oracle["records"][key]
        if row["threshold"]["bits"] is None:
            check(r["unresolved"] and control["unresolved"],"missing reference")
            continue
        s=row["spec"]["size"]
        check(r["valid"]==sum(v["success"] for v in row["methods"].values())==
              control["centered"]+control["alternate"] and r["probes"]==64 and
              control["orders"]==factorial(s) and r["submitted"]==140 and
              r["nodes"]==proof["verify"](row["threshold"]["proof"]),"replay discrepancy")
        check(control["tree_decisions"]==48*(s-1),"adaptive step count")
    for tag in FAMILIES:
        stats=single[tag]["memory"]
        check(stats["distances"]==stats["queries"]*data["experiments"]["actions"],"retrieval count")
    search=agents(root,panel,rows)
    timed=timing(root,panel,rows)
    num=numerical(root,panel,rows)
    outcome=gate(single)
    outcome["decisions"].update(search=search["advantage"],speed=timed["advantage"])
    spent=dict(training_and_pilots=data["reported_cpu"],load=setup["cpu"],
               agent_setup=read(root/"round-agent-cost/setup.json")["cpu"],
               timed_setup=read(root/"round-time-cost/setup.json")["cpu"],
               timed=timed["charged"]["cpu"])
    spent.update(geometry=sum(d["input_cpu"] for d in prices.values()),
                 reference=sum(d["reference_cpu"] for d in prices.values()),
                 policies=sum(v["cpu"] for p in prices.values() for v in p["actors"].values()),
                 agents=sum(search[k]["inclusive_cpu"] for k in FAMILIES),
                 milp=sum(num[k]["cpu"] for k in FAMILIES))
    report=dict(seed=SEED,training=data,single=single,agents=search,solves=timed,numerical=num,
                independent=audit["counts"],reachability=oracle["groups"],
                tree_decisions=oracle["tree_decisions"],gates=outcome,
                measured_cpu=spent,total_measured_cpu=sum(spent.values()))
    print("decisions",outcome["decisions"])
    print("measured CPU",report["total_measured_cpu"])
    raw=(json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
    if out.exists():
        check(out.read_bytes()==raw,"different report")
    else:
        with out.open("xb") as stream:
            stream.write(raw)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results"))
    p.add_argument("--out",type=Path)
    p.add_argument("--preliminary",action="store_true")
    run(**vars(p.parse_args()))
