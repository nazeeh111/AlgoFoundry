"""Package all omission runs only after checking the five independent cold starts."""
from argparse import ArgumentParser
from pathlib import Path
from algofoundry.scan_search import read,save
from algofoundry.two_attempts import require

COLD=(0,189,249,459,549)


def collect(data,cold,out):
    src=data/"records"
    alt=cold/"omitted-cold"
    base=read(src/"run.json")
    require(not base["cold"] and read(alt/"run.json")==dict(base,cold=True),"different cold experiment")
    def pack(root,indices):
        return [read(root/f"{i:03}.json") for i in indices]
    rows=pack(src,range(639))
    checks=pack(alt,COLD)
    require([rows[i] for i in COLD]==checks,"cold replay differs")
    out.mkdir(exist_ok=False,parents=True)
    save(out/"all.json",dict(signature=base,indices=COLD,rows=rows))
    clocks=data/"clocks"
    times=cold/"omitted-time"
    save(out/"time.json",dict(setup=read(clocks/"initial.json"),rows=pack(clocks,range(639)),
         cold=dict(setup=read(times/"initial.json"),rows=pack(times,COLD))))
    for name in ("section.json","section-time.json"):
        save(out/name,read(data/name))
    print(len(rows),"fits including",len(checks),"cross-checked from scratch")


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for k in ("data","cold","out"):
        p.add_argument("--"+k,type=Path,required=True)
    collect(**vars(p.parse_args()))
