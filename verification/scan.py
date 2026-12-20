"""Check the recurrent program census and each acquisition, without the model."""
from collections import Counter
from itertools import product
from hashlib import sha256
from math import comb
from pathlib import Path
from random import Random
import argparse
import json
import os
import subprocess

PLAN="1f5baf8ee9c2f1931c0c3f07d10a2f669280df7f"


def check(ok,reason):
    if not ok:
        raise ValueError(reason)


def programs():
    codes=[(list(w),d) for w in product(range(-1,2),repeat=7) for d in (-1,1)]
    codes.sort(key=lambda row:sum(a!=0 for a in row[0]))
    return [dict(weights=w,direction=d) for w,d in codes]


def pool():
    return [row for row in product(range(-4,5),repeat=5)
            if sum(row)==0 and 0<sum(abs(x) for x in row)<=8]


def matrix(all_rows,folder):
    path=folder/"scan-census"
    folder.mkdir(exist_ok=True,parents=True)
    subprocess.run([os.environ.get("CXX","c++"),"-O2","-std=c++17","-Wall","-Wextra","-pedantic",
                    "tests/scan.cpp","-o",str(path)],check=True)
    text=str(len(all_rows))+"\n"+"".join(" ".join(map(str,r))+"\n" for r in all_rows)
    raw=subprocess.run([str(path)],input=text.encode(),capture_output=True,check=True).stdout
    check(len(raw)==4374*len(all_rows) and max(raw)<=5,"census shape")
    return raw


def validate(version,ids,codes):
    packed=int.from_bytes(bytes.fromhex(version["mask"]),"little")
    check(packed==sum(1<<j for j in ids),"wrong posterior mask")
    check(version["count"]==len(ids) and version["choice"]==(codes[min(ids)] if ids else None),
          "wrong transition")


def verify(root,build):
    rows=pool()
    codes=programs()
    data=json.loads((root/"training.json").read_bytes())
    raw=matrix(rows,build)
    single=[r for r in rows if sum(map(abs,r))==2]
    check(data["plan"]==PLAN and data["pool_sizes"]==[len(single),len(rows)],"wrong pool")
    check(data["prediction_digest"]==sha256(raw).hexdigest() and data["shared_predictions"]==len(raw),
          "batch and scalar predictions differ")
    table={r:raw[i*4374:(i+1)*4374] for i,r in enumerate(rows)}
    init=range(len(codes))
    validate(data["initial"],init,codes)
    for name in ("active","fixed","large","cold","repeat"):
        section=data["rows"][name]
        keep=list(init)
        stream=iter(section["history"])
        usage=Counter(votes=0,queries=0,profiles=0)
        for phase in section["phases"]:
            xs=rows if phase["phase"]=="multiple" else single
            if name=="large":
                xs=sorted(xs,key=lambda v:-sum(i*abs(a) for i,a in enumerate(v)))
            for tick in range(phase["profiles"]+1):
                best=0
                expected=None
                n=len(keep)
                for v in xs:
                    row=table[v]
                    hist=Counter(row[j] for j in keep)
                    usage["votes"]+=n
                    disagreements=sum(k*(n-k) for k in hist.values())
                    if disagreements>best:
                        best=disagreements
                        expected=v
                        if name in ("large","fixed"):
                            break
                if tick==phase["profiles"]:
                    check(expected is None,"early stop with unresolved predictions")
                    continue
                record=next(stream)
                x=tuple(record["input"])
                check(expected==x and record["phase"]==phase["phase"],"different acquisition")
                first,second=record["boxes"]
                check([first.count(i)-second.count(i) for i in range(5)]==list(x),"wrong inputs")
                teacher=[]
                for j in range(5):
                    values=[sum(comb(v,j) for v in group) for group in (first,second)]
                    teacher.append(values)
                    if values[0]!=values[1]:
                        break
                check(teacher==record["observations"] and record["label"]==j,"subset observations")
                usage.update(dict(profiles=1,queries=len(teacher)))
                vote=Counter(table[x][k] for k in keep)
                check(record["votes"]==[vote[i] for i in range(6)],"votes")
                keep=[k for k in keep if table[x][k]==j]
                validate(record["after"],keep,codes)
            validate(phase["after"],keep,codes)
        check(next(stream,None) is None and usage==section["cost"],"receipt")
        print(name,dict(usage),"compatible",len(keep),flush=True)
    train=data["rows"]["active"]["history"]
    labels=[row["label"] for row in train]
    Random(int(sha256((PLAN+"/shuffle").encode()).hexdigest(),16)).shuffle(labels)
    keep=list(init)
    for rec,bad,label in zip(train,data["shuffled"],labels,strict=True):
        check(rec["input"]==bad["input"] and label==bad["label"],"permutation")
        x=tuple(rec["input"])
        keep=[k for k in keep if table[x][k]==label]
        validate(bad["after"],keep,codes)
    check(data["shuffled_count"]==len(keep),"shuffled survivors")
    check(json.loads((root/"scan.json").read_bytes())==train[-1]["after"]["choice"],"export")
    print("Reconstructed all",len(raw),"source votes and the complete update trajectories.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/scan"))
    p.add_argument("--build",type=Path,default=Path("build"))
    args=p.parse_args()
    verify(args.root,args.build)
