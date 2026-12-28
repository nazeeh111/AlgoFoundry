"""Account for exact anonymous schedule reuse, independent of answer bits.

A row signature is insensitive to the names of the tile candidates.
Group signatures also discard the row order, gate features and tie salt.
An exact hit is therefore conservative. A similar schedule can still
evade an equality test. This is not a statistical independence argument.
"""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import runpy

here=Path(__file__).resolve().parent
q=runpy.run_path(str(here/"tile_catalog.py"))
data=runpy.run_path(str(here/"committee_inputs.py"))["data"]
check,parse,token,write=(q[k] for k in ("check","parse","token","write"))


def signature(row):
    table={}
    def label(i):
        return table.setdefault(i,len(table))
    segments=[[[end,label(x),label(y)] for end,x,y in by_mode] for by_mode in row["ranges"]]
    return token([row["unit"],segments])


def index(batches):
    groups=Counter()
    rows=Counter()
    for batch in batches:
        pieces=sorted(map(signature,batch))
        rows.update(pieces)
        groups[token(pieces)]+=1
    return rows,groups


def audit(receipt,folder,development=None):
    def read_rows(folder,registry):
        for key,h in registry:
            entry=parse(folder/(key+".json"))
            check(entry["key"]==key and token(entry)==h,"group mismatch")
            yield entry["rows"]
    past={"history":index(r for _,_,_,r,_,_ in data())}
    if receipt["seed"]!=q["FIXTURE"]:
        pilot=parse(development/"manifest.json")
        check(pilot["seed"]==q["FIXTURE"] and len(pilot["rows"])==8,"development group reference")
        past["pilot"]=index(read_rows(development,pilot["rows"]))
    rows,groups=index(read_rows(folder,receipt["registry"]))
    check(len(groups)==sum(groups.values())==len(receipt["registry"]),"repeated group")
    overlap={}
    for name,(ar,ag) in past.items():
        check(len(ag)==sum(ag.values())=={"history":164,"pilot":8}[name],"duplicate prior group")
        if name=="pilot":
            check(not (set(ag)&set(past["history"][1])),"prior group also in development")
        overlap[name]=dict(old_rows=sum(ar.values()),old_groups=sum(ag.values()),
                           unique_groups=len(ag),largest_multiplicity=max(ag.values()),
                           repeated_rows=sum(rows[r] for r in rows if r in ar),
                           repeated_groups=sum(groups[g] for g in groups if g in ag))
        check(not overlap[name]["repeated_groups"],"repeated anonymous batch in "+name)
    return dict(origin=token(receipt),histogram=token(sorted(rows.items())),roster=token(sorted(groups)),
                groups=len(groups),rows=sum(rows.values()),distinct_rows=len(rows),overlap=overlap)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for key in ("catalog","folder","out","development"):
        p.add_argument("--"+key,type=Path,required=key!="development")
    a=p.parse_args()
    receipt=parse(a.catalog)
    if receipt["seed"]!=q["FIXTURE"] and a.development is None:
        from zipfile import ZipFile,Path as ArchivePath
        with ZipFile("results/tiles/development.zip") as z:
            result=audit(receipt,a.folder,ArchivePath(z)/"catalog")
    else:
        result=audit(receipt,a.folder,a.development)
    write(a.out,result)
    print(result)
