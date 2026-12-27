"""Generate a complete, searchable table from independently checked receipts."""
from argparse import ArgumentParser
import csv
import io
import json
import math
from pathlib import Path


def check(ok,reason):
    if not ok:
        raise ValueError(reason)


def both(items):
    z=list(items)
    return {axis:round(math.fsum(r[axis] for r in z),6) for axis in ("cpu","wall")}


def summary(root):
    def get(name):
        return json.loads((root/(name+".json")).read_bytes())
    study=get("study")
    audit=get("study-check")
    packed=get("certificates-check")
    tied=get("ties-check")
    cases=sorted(audit["episodes"])
    check(cases==sorted(study["inputs"])==sorted(tied["episodes"]) and len(cases)==84,
          "receipt roster")
    methods=sorted(audit["total"])
    check(len(methods)==45,"actor roster")
    fields=["signal","actor","queries","failures","unneeded_successes","excess_failures",
            "minimum_attained","simulated_fits","cpu_s","wall_s"]
    fields+=[term+"_"+f for term in ("month","triple") for f in
             ("savings","wins","losses","ties","tail","opposite_tail","denominator")]
    text=io.StringIO()
    write=csv.writer(text,lineterminator="\n")
    write.writerow(fields)
    report=dict(decisions=audit["decisions"],inputs=study["hours"]["load"]["load"],
                registry=study["timing"]["registry"]["load"],training=both(get("train-clock")["work"]),
                bounds=both(get("certificates-time")["episodes"]),
                ties=both(get("ties-time")["times"].values()),tasks={})
    for kind in ("pm25","dewpoint","all"):
        keys=[k for k in cases if kind=="all" or k.endswith("-"+kind)]
        d=report["tasks"][kind]=dict(
            summaries=both(study["hours"][k]["pilot"] for k in keys),
            calibration=both(study["hours"][k]["full"] for k in keys),
            schedules=both(t for k in keys for t in study["timing"][k]["actors"].values()),
            offers=sum(len(r["programs"]) for k in keys for r in study["inputs"][k]["traces"]),
            price=packed["tables"][kind]["bound"],
            variable=sum(tied["episodes"][k]["minimum"]!=tied["episodes"][k]["maximum"] for k in keys))
        by=audit["total"] if kind=="all" else audit["by_group"][kind]
        d["search"]={}
        for name in sorted(methods,key=lambda key:(by[key]["price"],key)):
            r=by[name]
            cost=d["search"][name]=both(study["timing"][k]["actors"][name] for k in keys)
            meta=packed["tables"][kind]["actors"][name]
            check(meta["excess"]==r["price"]-d["price"]["queries"],"incorrect price accounting")
            row=[kind,name,r["price"],r["rejections"],r["wasted_success"],meta["extra_failures"],
                 meta["exact"],r["lookaheads"],cost["cpu"],cost["wall"]]
            if kind!="all":
                # Calculate both tails by subset sums. A flip reaches
                # at least the observed sum iff its subset sums to <=0.
                delta=[a["actors"][name]["price"]-a["actors"]["direct-4"]["price"]
                       for k in keys for a in (audit["episodes"][k],)]
                for t in ("paired","triples"):
                    s=r[t]
                    if t=="triples":
                        delta=[sum(delta[i:i+3]) for i in range(0,len(delta),3)]
                    terms={0:1}
                    for value in delta:
                        new=terms.copy()
                        for pos,z in terms.items():
                            new[pos+value]=new.get(pos+value,0)+z
                        terms=new
                    tails=[sum(m for i,m in terms.items() if i*sign<=0) for sign in (1,-1)]
                    zero=delta.count(0)
                    check(sum(delta)==s["savings"] and tails[0]==s["tail"] and
                          zero+s["favorable"]+s["adverse"]==s["n"] and sum(terms.values())==s["denominator"],
                          "sign calculation")
                    row+=[s["savings"],s["favorable"],s["adverse"],zero,*tails,s["denominator"]]
            else:
                row+=[""]*(len(fields)-len(row))
            write.writerow(row)
    r=report["tasks"]["all"]
    diff=by["direct-4"]["price"]-by["impact"]["price"]
    seconds=r["search"]["impact"]["cpu"]-r["search"]["direct-4"]["cpu"]
    r["break_even_ms"]=1000*seconds/diff
    return text.getvalue().encode(),(json.dumps(report,sort_keys=True,separators=(",",":"))+"\n").encode()


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/experiment-order"))
    p.add_argument("--write",action="store_true")
    args=p.parse_args()
    for name,blob in zip(("comparisons.csv","costs.json"),summary(args.root),strict=True):
        dest=args.root/name
        if args.write and not dest.exists():
            with dest.open("xb") as f:
                f.write(blob)
        check(dest.read_bytes()==blob,"stale "+name)
        print(name,len(blob))
