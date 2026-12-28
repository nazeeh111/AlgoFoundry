"""Regenerate the seven exposure times independently, then replay each purchase."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from bisect import bisect_right
import json
import runpy

training=runpy.run_path(str(Path(__file__).with_name("committee_training.py")))
check=training["check"]


def arrange(original):
    keys=sorted((sha256(b"AlgoFoundry/order/v1/"+str(i).encode("ascii")).hexdigest(),i)
                for i in range(164))
    labels={i:bisect_right((18,36,52,68,80,122),j) for j,(_,i) in enumerate(keys)}
    records=original.decode("ascii").splitlines()
    h=[k for k,row in enumerate(records) if row[:1].isalpha()]
    check(len(h)==len(labels) and int(records[0])==164,"roster")
    for i,k in enumerate(h):
        prefix,_=records[k].rsplit(" ",1)
        records[k]=prefix+" "+str(labels[i])
    return ("\n".join(records)+"\n").encode(),[labels[i] for i in range(164)]


def verify(original,folder,executable,out):
    text,labels=arrange(original)
    raw=(folder/"mixed.json").read_bytes()
    ledger=json.loads(raw)
    ticket=json.loads((folder/"mixed-clock.json").read_bytes())
    digest=sha256(raw).hexdigest()
    base=sha256(original).hexdigest()
    check(ticket["summary"]==digest and len(ticket["cpu"])==7 and
          all(type(v) in (float,int) and 0<v<1e6 for v in ticket["cpu"]),"timing")
    check(ledger["curriculum"]==dict(method="order-v1",original=base,groups=labels)
          and ledger["mode"]=="growing" and len(ledger["stages"])==7,"curriculum")
    verified=training["audit"](ledger,text,executable)
    verified.update(source=digest,original=base,mode="mixed")
    data=(json.dumps(verified,sort_keys=True,separators=(",",":"))+"\n").encode()
    if not out.exists():
        with out.open("xb") as f:
            f.write(data)
    check(data==out.read_bytes(),"changed audit")
    print("verified mixed order",verified["checks"],verified["receipts"],flush=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("executable","folder","out"):
        p.add_argument("--"+name,type=Path,required=True)
    verify(training["readers"]["reconstruct"](),**vars(p.parse_args()))
