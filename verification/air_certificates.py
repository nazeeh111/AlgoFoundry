"""Check retrospective bounds and separate unavoidable from excess work.

Uses the independent transversal checker. No policy, trainer or encoder
imports. Each lower bound fixes the same loss and canonical winner that
the study audit obtained by repricing every eligible algorithm.
"""
from argparse import ArgumentParser
from pathlib import Path
from collections import Counter
import runpy

p=runpy.run_path(str(Path(__file__).with_name("trial_proofs.py")))
read,check,raw,token=(p[k] for k in ("read","check","raw","token"))


def collect(root):
    source=read(root/"study.json")
    groups=read(root/"study-proof.json")["groups"]
    reference=read(root/"study-check.json")
    names=sorted(reference["episodes"])
    check(len(names)==84 and names==sorted(source["inputs"])==sorted(groups),"missing episodes")
    rows=[]
    verdicts=[]
    groups_id=[]
    for key in names:
        doc=source["inputs"][key]
        check(token(doc)==groups[key]["digest"] and key==doc["name"],"different calibration")
        ids=[]
        for cal,record in zip(doc["calibration"],doc["traces"],strict=True):
            ids.append(len(rows))
            rows.append(record)
            verdicts.append([cal["limit"]<cal["pay"][code] for code in record["programs"]])
        groups_id.append(ids)
    check(len(rows)==778,"series count")
    return reference,names,rows,verdicts,groups_id


def run(root,proof,clock,out):
    study,keys,rows,labels,groups=collect(root)
    doc=read(proof)
    trial=read(clock)
    check(token(study)==doc["study"] and keys==doc["names"],"study reference")
    p["validate_time"](trial["prepare"])
    # The shared checker names its anonymous column array "coords".
    # Authenticate the raw records before making the same translation
    # as the independent registered audit. Only the lengths are used.
    check(token(rows)==doc["source"] and token(labels)==doc["responses"],"unbound records")
    check(token(doc)==trial["source"],"proof timing provenance")
    core=[dict(r,coords=list(range(len(f)))) for r,f in zip(rows,labels,strict=True)]
    entries=[]
    for group,receipt,elapsed in zip(groups,doc["proofs"],trial["episodes"],strict=True):
        check(group==receipt["group"],"episode indices")
        p["validate_time"](elapsed)
        entries.append(p["certify"]([core[j] for j in group],[labels[j] for j in group],receipt))
    result=dict(source=token(doc),episodes=entries,total=sum(x["queries"] for x in entries),
                additional=sum(x["additional"] for x in entries),cuts=sum(x["cuts"] for x in entries))
    tables={}
    for group in ("pm25","dewpoint","all"):
        count=Counter()
        gaps={name:Counter() for name in study["total"]}
        for name,witness in zip(keys,result["episodes"],strict=True):
            if group!="all" and not name.endswith(group):
                continue
            data=study["episodes"][name]
            check(data["loss"]==witness["loss"] and data["objective"]==witness["model"],"different answer")
            pos=data["necessary_success"]
            neg=witness["queries"]-pos
            check(data["loss"]+pos==witness["first_or_retry"],"winner disclosure")
            count.update(dict(queries=witness["queries"],positive=pos,negative=neg,cuts=witness["cuts"],
                              winner=witness["first_or_retry"],additional=witness["additional"]))
            for actor,u in data["actors"].items():
                over=u["price"]-witness["queries"]
                check(u["rejections"]>=neg and over==u["rejections"]-neg+u["wasted_success"],
                      "invalid cost gap")
                gaps[actor].update(dict(excess=over,extra_failures=u["rejections"]-neg,
                                        extra_success=u["wasted_success"],exact=int(over==0)))
        print(group,dict(count),{k:dict(gaps[k]) for k in ("impact","direct-4")},flush=True)
        tables[group]=dict(bound=count,actors=gaps)
    with out.open("xb") as f:
        f.write(raw(dict(result,tables=tables)))


if __name__=="__main__":
    q=ArgumentParser(description=__doc__)
    q.add_argument("--root",type=Path,default=Path("results/experiment-order"))
    for name in ("proof","clock","out"):
        q.add_argument("--"+name,type=Path,required=True)
    run(**vars(q.parse_args()))
