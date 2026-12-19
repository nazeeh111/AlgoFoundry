"""Check archived records and compare independent full reruns without clock values."""
from pathlib import Path
import argparse
import hashlib
import json
import gzip


def ensure(ok,reason):
    if not ok:
        raise ValueError(reason)


def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def training(ref,copy=None):
    counts=dict(seeds=0,weights=0,tables=0,histories=0,labels=0,completions=0)
    for seed in ("101","211","307","401","503"):
        home=ref/seed
        meta=json.loads((home/"run.json").read_text())
        ensure(meta["seed"]==int(seed) and len(meta["checkpoints"])==8,"bad seed record")
        counts["seeds"]+=1
        for key,receipt in meta["checkpoints"].items():
            for ext,prop,field in [(".af","sha256","weights"),(".table.json","table_sha256","tables")]:
                ensure(digest(home/(key+ext))==receipt[prop],"checkpoint receipt")
                if copy:
                    ensure(digest(copy/seed/(key+ext))==receipt[prop],f"{seed} {key+ext} differs")
                counts[field]+=1
        for i,row in enumerate(meta["collection"]):
            path=f"phase{i}.jsonl.gz"
            raw=gzip.decompress((home/path).read_bytes())
            ensure(hashlib.sha256(raw).hexdigest()==row["sha256"],"training experience digest")
            ensure(len(raw.splitlines())==row["decisions"],"decision count")
            if copy:
                ensure(gzip.decompress((copy/seed/path).read_bytes())==raw,"different experience")
            counts["histories"]+=1
            counts["labels"]+=row["decisions"]
            counts["completions"]+=row["completions"]
        if copy:
            replica=json.loads((copy/seed/"run.json").read_text())
            for field in ("seed","checkpoints","schedule","phases","width","fit","collection"):
                ensure(clean(meta[field])==clean(replica[field]),f"{seed} {field} differs")
    return counts


CLOCKS={"cpu_us","choice_cpu_us","exact_with_check_us","search_us","times",
        "limit_us","cpu","cpu_cap_us","wall_s","cpu_s"}


def clean(x):
    if isinstance(x,list):
        return [clean(v) for v in x]
    if isinstance(x,dict):
        return {k:clean(v) for k,v in x.items() if k not in CLOCKS}
    return x


def records(folder,name):
    path=folder/(name+".jsonl.gz")
    data=gzip.decompress(path.read_bytes())
    identity=digest(folder/"manifest.json")
    ensure(path.with_suffix(".sha256").read_text().split()==
           [hashlib.sha256(data).hexdigest(),identity],f"receipt failure on {name}")
    return [json.loads(x) for x in data.splitlines()]


def panels(ref,copy=None):
    bound=json.loads((ref/"manifest.json").read_bytes())
    for path,h in bound["sources"].items():
        ensure(digest(Path(path))==h,"changed since lock: "+path)
    if copy:
        new=json.loads((copy/"manifest.json").read_bytes())
        for key in ("inputs","sources"):
            ensure(bound[key]==new[key],"wrong replica "+key)
    names=sorted(f.name.split(".")[0] for f in ref.glob("*.jsonl.gz"))
    ensure(len(names)==18,"expected 14 evaluations and four diagnostics")
    counts={}
    programs=steps=0
    h=hashlib.sha256()
    for name in names:
        old=records(ref,name)
        if copy:
            new=records(copy,name)
            ensure(len(old)==len(new),"wrong panel size "+name)
            for i,(a,b) in enumerate(zip(old,new,strict=True)):
                ensure(clean(a)==clean(b),f"semantic mismatch in {name}, row {i}")
        for row in old:
            for p in row.get("solutions",{}).values():
                programs+=1
                steps+=len(p["trace"])
        counts[name]=len(old)
        h.update(json.dumps([name,clean(old)],sort_keys=True,separators=(",",":")).encode())
    if copy:
        a,b=(json.loads((f/"summary.json").read_text()) for f in (ref,copy))
        ensure(clean(a)==clean(b),"summary changed outside clock-dependent values")
    return dict(records=counts,digest=h.hexdigest(),native_programs=programs,
                native_moves=steps,inputs=bound["inputs"]["target_count"])


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--training",type=Path,help="directory of the five independently generated seed directories")
    p.add_argument("--evaluation",type=Path,help="fresh directory with the same 18 panels and summary")
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    result=dict(training=training(Path("checkpoints/research"),a.training),
                evaluation=panels(Path("results/locked"),a.evaluation),
                retrained_match=a.training is not None,reevaluated_match=a.evaluation is not None,
                compared_without=sorted(CLOCKS))
    text=json.dumps(result,indent=2,sort_keys=True)+"\n"
    if a.out:
        if a.out.exists():
            ensure(a.out.read_text()==text,"changed summary")
        else:
            a.out.write_text(text)
    print(text)


if __name__=="__main__":
    main()
