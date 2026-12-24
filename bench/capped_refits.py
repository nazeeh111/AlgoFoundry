"""Retrospective check of an early rejection rule for deletion certificates."""
from argparse import ArgumentParser
from dataclasses import asdict
from pathlib import Path
from algofoundry.close_deletions import close
from algofoundry.scan_search import read,save
from algofoundry.trace_fit import learn
from algofoundry.train_correction import clock, duration, prepare, summary, witness
from algofoundry.two_attempts import require, Segment, Policy
from algofoundry.influence import fresh


def run(inputs,source,out,timing):
    tasks = {row["key"]:prepare(row) for row in read(inputs)}
    out.mkdir(exist_ok=False,parents=True)
    timing.mkdir(exist_ok=False,parents=True)
    for f in sorted(source.glob("*.json")):
        archive = read(f)
        seg=Segment(Policy.load(archive["start"]),Policy.load(archive["end"]),archive["top"])
        data=fresh([tasks[key] for key in archive["source"]])
        def ask(i,x,y):
            return seg.play(data[i],x,y)
        books=[{} for t in data]
        start=clock()
        full,batches=learn(books,ask,capped=True)
        fit=duration(start)
        check=summary(data)
        control=archive["methods"]["capped"]
        require(batches==control["batches"] and check==control["learning"],"different first pass")
        first=[len(t.log) for t in data]
        mark=clock()
        refits,extra=close(books,ask)
        more=duration(mark)
        def key(row):
            return (row["loss"],list(row["counts"]),list(row["chosen"]),row["omitted_loss"],row["unresolved"])
        require([key(asdict(r)) for r in refits]==[key(t) for t in archive["records"]],"different fit")
        record=dict(first=first,steps=extra,totals=summary(data),traces=[witness(t,0) for t in data])
        save(out/f.name,record)
        save(timing/f.name,dict(fit=fit,close=more))
        print(f.stem,check["measured"],control["closed"]["measured"],record["totals"]["measured"],
              len(extra)-1,round(more["cpu"],4),flush=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--inputs",type=Path,default=Path("results/correction-inputs.json"))
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    run(**vars(p.parse_args()))
