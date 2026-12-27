"""Independent calibration and schedule verifier for a lossless coding trial."""
from argparse import ArgumentParser
from collections import defaultdict
from datetime import datetime,timedelta
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile


def check(ok,message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def raw(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":")).encode()


def digest(obj):
    return sha256(raw(obj)).hexdigest()


def materials(part):
    check(part in ("pilot","study"),"partition")
    folder=Path("data/air")
    dates=[datetime(2013,3,1)+timedelta(hours=i) for i in range(35064)]
    check(dates[-1]==datetime(2017,2,28,23),"hour grid")
    calendar=[(d.year,d.month) for d in dates]
    keys={d:f"{d[0]:04}-{d[1]:02}" for d in set(calendar)}
    grouped=defaultdict(lambda:defaultdict(list))
    manifest=read(folder/"manifest.json")
    totals=[0,0]
    with ZipFile(folder/"stations.zip") as z:
        check(z.read("CREDIT.txt").decode()==manifest["credit"],"attribution")
        check(sorted(z.namelist())==sorted(["CREDIT.txt"]+[name+".csv"
              for name in manifest["stations"]]) and len(z.namelist())==13,"files")
        for name,record in sorted(manifest["stations"].items()):
            payload=z.read(name+".csv")
            check(sha256(payload).hexdigest()==record["extract"],"changed observation")
            lines=payload.decode("ascii").splitlines()
            check(lines[0]=="pm25_x10,dewpoint_x10","column order")
            batches=defaultdict(list)
            for d,line in zip(calendar,lines[1:],strict=True):
                words=line.split(",")
                for j,(key,number) in enumerate(zip(("pm25","dewpoint"),words,strict=True)):
                    v=int(number) if number else None
                    if v is not None:
                        check(-32768<=v<=32767 and str(v)==number,"representation")
                    else:
                        totals[j]+=1
                    batches[keys[d]+"-"+key].append(v)
            for group,series in batches.items():
                grouped[group][tuple(series)].append(name)
    check(totals==[8739,403] and len(grouped)==96,"observed grid")
    chosen={}
    seen=set()
    for key,batch in sorted(grouped.items()):
        rows=[]
        for sample,sites in batch.items():
            check(sample not in seen,"duplicate series")
            seen.add(sample)
            rows.append(dict(sites=sites,key=key+"-"+sites[0],values=sample))
        if (key[:7]<"2013-09")== (part=="pilot"):
            chosen[key]=rows
    check(len(chosen)==(12 if part=="pilot" else 84)
          and sum(map(len,chosen.values()))==(114 if part=="pilot" else 778),"roster")
    return chosen


def scores(values):
    """Direct cost on the 45 simulated residuals, with all 16 widths."""
    columns=[]
    for rule in range(32):
        trial=[]
        for a,b,c,x in zip(values,values[1:],values[2:],values[3:]):
            if rule==31:
                estimate=sorted((a,b,c))[1]
            else:
                p,q=(8,-4) if rule==30 else (rule//3-4,rule%3-1)
                estimate=((4+p)*c+(q-p)*b-q*a+2)//4
            actual=(x-estimate)%65536
            trial.append(2*actual if actual<32768 else 2*(65535-actual)+1)
        length=min(45*(k+1)+sum(v//(1<<k) for v in trial) for k in range(16))
        columns.append((sum((q+1)//2 for q in trial),length))
    return columns


def schedule(values,row):
    raw=[v for v in values if v is not None][:96]
    check(len(raw)==96,"short pilot")
    truth=dict(mean=sum(raw)*100//96,largest=max(raw),smallest=min(raw),
               spread=sum(abs(raw[j]-raw[j-1]) for j in range(1,96))*100//95)
    check(row["features"]==truth and row["unit"]==32768,"sensor mismatch")
    samples=raw if any(x%10 for x in raw) else [x//10 for x in raw]
    lhs=scores(samples[:48])
    rhs=scores(samples[48:])
    choices={}
    check(len(row["ranges"])==2,"charts")
    for style,steps in enumerate(row["ranges"]):
        start=0
        previous=None
        for end,i,j in steps:
            check(start<=end<=65536 and (i,j)!=previous,"interval")
            for t in (start,end):
                costs=[(x[style]*(65536-t)+y[style]*t,c) for c,(x,y) in
                       enumerate(zip(lhs,rhs,strict=True))]
                # Pairwise affine comparisons at both endpoints imply
                # the same top two throughout the whole segment.
                answer=[choices.setdefault(idx,len(choices)) for _,idx in sorted(costs)[:2]]
                check(answer==[i,j],"wrong code recommendation")
            previous=(i,j)
            start=end+1
        check(start==65537,"incomplete pilot")
    check(list(choices)==row["programs"],"permutation")


def check_rates(seq,meta):
    watch=sha256()
    paid=[]
    for _ in range(32):
        header=seq.read(4)
        check(len(header)==4,"missing frame")
        length=int.from_bytes(header,"big")
        packet=seq.read(length)
        check(len(packet)==length and 1<=length<5000,"payload")
        paid.append(length)
        watch.update(header+packet)
    check(meta["pay"]==paid and watch.hexdigest()==meta["frames"],"serialized candidate")


def run(part,root,timing,writer,out):
    groups=materials(part)
    expect={key+".json" for key in groups}
    check({p.name for p in root.glob("*.json")}==expect and
          {p.name for p in timing.glob("*.json")}==expect|{"load.json"},"file inventory")
    # The acquisition driver writes the particulate episode first in each month.
    order=sorted(groups,key=lambda k:(k[:7],k.endswith("dewpoint")))
    check(read(timing/"load.json")["inputs"]==digest([(k,groups[k]) for k in order]),
          "input identity")
    overview={}
    for key in order:
        records=groups[key]
        name=key+".json"
        data=read(root/name)
        clock=read(timing/name)
        check(digest(data)==clock["record"] and data["origin"]==digest(records) and
              data["name"]==key and all(min(clock[k].values())>=0 for k in ("pilot","full")),
              "inconsistent case")
        inputs=[]
        for r in records:
            v=r["values"]
            inputs.append(" ".join([str(len(v))]+[str(i if i is not None else -40000) for i in v]))
        seq=BytesIO(subprocess.check_output([str(writer.resolve())],input=("\n".join(inputs)+"\n").encode()))
        size=0
        labels=0
        for item,row,meta in zip(records,data["traces"],data["calibration"],strict=True):
            values=item["values"]
            check(row["key"]==item["key"] and row["sites"]==item["sites"],"different input")
            schedule(values,row)
            check_rates(seq,meta)
            count=sum(x is not None for x in values)
            check(meta["limit"]==min(meta["pay"])+(count+511)//512,"threshold")
            size+=count
            labels+=len(row["programs"])
        check(not seq.read(1),"unused data")
        overview[key]=dict(digest=digest(data),tasks=len(records),samples=size,exposed=labels)
        print("verified",key,flush=True)
    with out.open("xb") as f:
        f.write(raw(dict(part=part,groups=overview,frames=32*sum(map(len,groups.values()))))+b"\n")


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("part",choices=("pilot","study"))
    for field in ("root","timing","writer","out"):
        p.add_argument("--"+field,type=Path,required=True)
    run(**vars(p.parse_args()))
