"""Reconcile the independent and ascending field receipts after both runs.

This is a resource audit. The field reader checks all physical formulas.
Here, reconstruct the prompt batches, counts and aggregate clocks from
the separate timing and decision records. Compare paired outcomes without
importing the scoring code.
"""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from fractions import Fraction
from hashlib import sha256
from math import fsum,isclose,isfinite
from pathlib import Path
from statistics import median
import json
import runpy

HERE=Path(__file__).parent
v=runpy.run_path(str(HERE/"read_transfer.py"))
m=v["control"]
read,check,raw=(v[k] for k in ("read","check","raw"))


def valid(clock):
    check(set(clock)=={"cpu","wall"} and all(type(x) in (int,float) and isfinite(x) and x>=0
          for x in clock.values()),"invalid duration")
    return clock


def duration(records):
    return {k:fsum(valid(t)[k] for t in records) for k in ("cpu","wall")}


def confirm(items,rollup):
    x=duration(items)
    for metric in x:
        check(isclose(rollup[metric]["total"],x[metric],abs_tol=1e-12,rel_tol=2e-12) and
              rollup[metric]["median"]==median(t[metric] for t in items),"clock totals")
    return x


def tokens(batch,keys):
    def wave(rows):
        for index in range(max(map(len,rows),default=0)):
            yield [r[index] for r in rows if index<len(r)]
    first,repairs,again=[],[],[]
    for k in keys:
        size=int(k.split("-")[2])-1
        log=batch[k]
        a,b=log["branch"][:size],log["branch"][size:]
        check(len(a)==size and len(b)==(0 if log["flip"] is None else size-1-log["flip"]),
              "prompt count by path")
        first.append(a)
        again.append(b)
        repairs.extend(log["repair"])
    middle=[repairs[j:j+16] for j in range(0,len(repairs),16)]
    total=Counter()
    for part in [*wave(first),*middle,*wave(again)]:
        lengths=[n for row in part for n in row["tokens"]]
        check(len(lengths)==2*len(part) and 0<len(part)<=16 and
              all(type(k) is int and k>0 for k in lengths),"invalid prompt lengths")
        total.update(prompts=len(lengths),tokens=sum(lengths),padded=max(lengths)*len(lengths))
    return total


def aligned(path,clock):
    check(sha256(path.read_bytes()).hexdigest()==clock["digest"],"time stamp for wrong result")
    return read(path)


def attempts(records,report):
    # Recreate first, second, loss, requests and the actual block contrasts.
    results=report["subsets"]["all"]["arms"]
    check(len(results)==41,"partial report")
    for name,s in results.items():
        first=second=0
        total=Counter()
        for key,arms in records:
            r=arms[name]
            a=r["trials"]
            check(1<=len(a)<=2 and (len(a)==1)==a[0]["success"],"attempt limit")
            first+=int(a[0]["success"])
            second+=int(a[-1]["success"])
            total.update(requested=len(a),prefixes=r["prefixes"],distinct=r["distinct"])
        total.update(one=first,two=second,loss=2*len(records)-first-second)
        check(dict(total)==s,"incorrect controller totals")
    for group in ("heat","aperture","all","heat-shift","aperture-shift"):
        data=[(k,r) for k,r in records if group=="all" or k.startswith(group.split("-")[0]+"-")
              and (not group.endswith("-shift") or k.endswith("-shift"))]
        pairs=report["pairs"][group]
        check(set(pairs)==set(results)-{"trained"},"absent paired outcome")
        for name,row in pairs.items():
            losses=[]
            by_instrument=defaultdict(int)
            for k,arms in data:
                def cost(model):
                    return sum(not p["success"] for p in arms[model]["trials"])
                diff=cost(name)-cost("trained")
                losses.append(diff)
                by_instrument[k.rsplit("-",1)[0]]+=diff
            d=list(by_instrument.values())
            p=v["tail"](d)
            expected=dict(saved=sum(d),wins=sum(a>0 for a in losses),ties=losses.count(0),
                      losses=sum(a<0 for a in losses),blocks=len(d),positive_blocks=sum(a>0 for a in d),
                      negative_blocks=sum(a<0 for a in d),p=str(p),passes=p<Fraction(1,20) and sum(d)>0)
            check(row==expected,"incorrect blocked outcomes "+name+"/"+group)
    criteria=report["criteria"]
    basic={"initial","damped","damped_floor","next_phase","distance","residual","inverse","quadratic"}
    agents={a for a in results if a.startswith(("discrepancy-","puct-","beam-"))}|{"random","portfolio","knn","qwen"}
    controls=basic|agents
    decisions=dict(transfer={"initial"},cumulative={"initial","stage-1","stage-3"},shifted={"initial"},
                   controls=controls,all_comparators=set(results)-{"trained"})
    for k,others in decisions.items():
        sides=["heat-shift","aperture-shift"] if k=="shifted" else ["heat","aperture"]
        check(criteria[k]==all(report["pairs"][g][z]["passes"] for g in sides for z in others),
              "different compound criterion "+k)


def run(root,clocks,fixture=False):
    meta=read(root/"run.json")
    keys=list(m["keys"](fixture))
    check(meta["fixtures"]==fixture and keys==meta["keys"],"wrong panel")
    selection=read(clocks/"selection.json")
    replica=read(clocks/"replication.json")
    aggregate=read(clocks/"total.json")
    totals=read(root/"summary.json")
    n=len(keys)//12
    allfiles={f"{i:03}.json" for i in range(n)}
    second={f"{i:03}.json" for i in range(n//2,n)}
    claimed=set(selection["from_replay"])
    a,b=map(set,(selection["ascending"],selection["independent"]))
    check(a<=allfiles and b<=second and a|b==allfiles and selection["overlap"]==sorted(a&b),
          "mixed original coverage")
    check(claimed==(set() if a==allfiles else second) and claimed<=b,"not the first designated panel")
    check(replica["identical"]==sorted(second) and set(replica["duplicate"])==second,
          "incomplete replication")
    check({p.name for p in (root/"frozen").glob("*.json")}==allfiles==
          {p.name for p in (clocks/"frozen").glob("*.json")},"missing language files")
    records=[]
    stamps=[]
    for key in keys:
        timer=read(clocks/"cases"/(key+".json"))
        row=aligned(root/"cases"/(key+".json"),timer)
        check(row["key"]==key,"key mismatch")
        stamps.append(timer)
        records.append((key,row["agents"]))
    regular={}
    for kind,source in (("agents","agents"),("unknown","unknown")):
        expected=set(meta[source])
        check(all(set(r[kind])==expected for r in stamps),"missing clock "+kind)
        regular[kind]={k:confirm([s[kind][k] for s in stamps],aggregate[kind][k]) for k in sorted(expected)}
    for name in ("real","state"):
        regular[name]=confirm([s[name] for s in stamps],aggregate[name])
    regular["verification"]=duration([z for c in stamps for z in c["verify"].values()])
    regular["load"]=valid(read(clocks/"load.json"))
    qwen=aggregate["qwen"]
    check(n==qwen["batches"],"batch count")
    loads=replica["loads"]
    aa,bb=selection["loads"]
    expected=loads["original"][:aa]+(loads["replay"][:bb] if claimed else [])
    check(expected==qwen["prefix"]==[read(p) for p in sorted(clocks.glob("qwen-load-*.json"))],
          "wrong prefix accounting")
    all_loads=loads["original"]+loads["replay"]
    for item in all_loads:
        check(item["model"]==meta["frozen"]==m["FROZEN"] and item["prefix"]=={"branch":59,"repair":69}
              and item["starts_at"] in allfiles,"language setup")
    runtime=[]
    repeated=[]
    counted=Counter()
    dup=Counter()
    serial=[]
    threads=[]
    for index,name in enumerate(sorted(allfiles)):
        start=index*12
        timer=read(clocks/"frozen"/name)
        batch=aligned(root/"frozen"/name,timer)
        audience=keys[start:start+12]
        check(set(batch)==set(audience),"batch order")
        efforts=tokens(batch,audience)
        counted.update(efforts)
        runtime.append(timer)
        (threads if name in claimed else serial).append(timer)
        for k in efforts:
            check(timer[k]==efforts[k],"token totals")
        if name in second:
            extra=replica["duplicate"][name]
            check(timer["digest"]==extra["digest"] and all(extra[k]==efforts[k] for k in efforts),
                  "replication counters")
            repeated.append(extra)
            (serial if name in claimed else threads).append(extra)
            dup.update(efforts)
        for j,k in enumerate(audience,start):
            records[j][1]["qwen"]=batch[k]
    check(all(qwen[k]==counted[k] for k in counted) and
          counted["prompts"]==read(root/"audit.json")["language_prompts"],"wrong prompt totals")
    attempts(records,totals)
    for k,t in (("time","generation"),("setup","setup")):
        confirm([z[k] for z in runtime],qwen[t])
    def recorded(cl):
        return {key:duration([r[key] for r in cl]) for key in ("setup","time")}
    worker_files=set()
    for w in replica["workers"]:
        check(w["workers"]==2 and w["model"]==meta["frozen"] and worker_files.isdisjoint(w["files"])
              and set(w["files"])<=second,"reverse worker files")
        valid(w["time"])
        worker_files.update(w["files"])
    return dict(cases=len(keys),controllers=41,all_regular=regular,panel_prompts=dict(counted),
                replicated_prompts=dict(dup),panel=recorded(runtime),duplicate=recorded(repeated),
                serial=recorded(serial),reverse_threads=recorded(threads),replicated_batches=len(repeated),
                all_loads=duration([r["cost"] for r in all_loads]),initializations=len(all_loads),
                reverse_with_process_time=len(worker_files),without_process_time=len(second-worker_files),
                criteria=totals["criteria"])


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/fields"))
    p.add_argument("--clocks",type=Path,default=Path("results/field-time"))
    p.add_argument("--fixture",action="store_true")
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    report=run(args.root,args.clocks,args.fixture)
    with args.out.open("xb") as f:
        f.write(raw(report))
    print(report["panel_prompts"],report["criteria"],flush=True)
