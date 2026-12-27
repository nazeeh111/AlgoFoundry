"""Load exact integer station series and keep months disjoint."""
from calendar import monthrange
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json

from algofoundry.two_attempts import require

SIGNALS=("pm25","dewpoint")
MANIFEST=Path("data/air/manifest.json")
MONTHS=tuple((2013+k//12,k%12+1) for k in range(2,50))
EXPOSED=6


def sources(folder=MANIFEST.parent):
    doc=json.loads((folder/"manifest.json").read_bytes())
    sites=doc["stations"]
    require(len(sites)==12,"station list")
    with ZipFile(folder/"stations.zip") as archive:
        require(len(archive.namelist())==13 and
                set(archive.namelist())=={site+".csv" for site in sites}|{"CREDIT.txt"}
                and sum(info.file_size for info in archive.infolist())<10_000_000,"station archive")
        require(archive.read("CREDIT.txt").decode()==doc["credit"],"credit")
        for site,r in sorted(sites.items()):
            payload=archive.read(site+".csv")
            require(sha256(payload).hexdigest()==r["extract"],"modified series")
            head,*lines=payload.splitlines()
            require(head==b"pm25_x10,dewpoint_x10" and len(lines)==35064,"layout")
            vals=[[],[]]
            for line in lines:
                a,b=line.split(b",")
                vals[0].append(int(a) if a else None)
                vals[1].append(int(b) if b else None)
            yield site,vals


def devices(folder=MANIFEST.parent):
    """Deduplicate complete series, including the missingness pattern."""
    records={}
    for site,values in sources(folder):
        pos=0
        for y,m in MONTHS:
            stop=pos+24*monthrange(y,m)[1]
            for variable,series in zip(SIGNALS,values,strict=True):
                key=f"{y:04}-{m:02}-{variable}"
                sample=tuple(series[pos:stop])
                records.setdefault(key,{}).setdefault(sample,[]).append(site)
            pos=stop
        require(pos==35064,"calendar")
    return records


def batches(part):
    require(part in ("pilot","study"),"choose development or test months")
    records=devices()
    seen=set()
    for u,(y,m) in enumerate(MONTHS):
        for signal in SIGNALS:
            group=f"{y:04}-{m:02}-{signal}"
            rows=[]
            for sample,names in records[group].items():
                require(sample not in seen and sum(x is not None for x in sample)>=96,
                        "repeated or insufficient series at "+group)
                seen.add(sample)
                rows.append(dict(key=group+"-"+names[0],sites=names,values=sample))
            if (u<EXPOSED)==(part=="pilot"):
                yield group,rows


if __name__=="__main__":
    from collections import Counter
    for p in ("pilot","study"):
        u=dict(batches(p))
        print(p,len(u),"months by site count",Counter(len(q) for q in u.values()))
        for a in SIGNALS:
            rows=[v for key,items in u.items() if key.endswith(a) for v in items]
            n=[sum(x is not None for x in r["values"]) for r in rows]
            print(p,a,len(rows),sum(len(r["values"]) for r in rows),sum(n),min(n))
