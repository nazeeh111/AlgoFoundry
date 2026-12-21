"""Paired pilot comparison of one explicit intervention on each decision."""
from algofoundry.round_development import known
from algofoundry.round_joint import protect,adjugate,conditional_last
from algofoundry.round_model import Actor
from algofoundry.rounding import proposal
from algofoundry.scan_search import read,save
from collections import Counter
from pathlib import Path
import argparse


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--src",type=Path,default=Path("results/round-pilots/stage"))
    p.add_argument("--out",type=Path,default=Path("results/round-pilots/joint.json"))
    options=p.parse_args()
    actor=Actor(read(options.src/"learn-101.json")["checkpoints"]["288"])
    out={}
    for tag in ("forecast","block","derivative"):
        stat=Counter()
        records={}
        for name,opt,gain,f in known(tag):
            row={}
            for label,policy in (("first","first"),("smallest","smallest"),("tournament","tournament"),("pilot",actor)):
                a=proposal(opt,f,gain,policy)
                z=protect(opt,f,gain,policy)
                stat[label]+=int(a["success"])
                stat[label+"+joint"]+=int(z["success"])
                stat[label+" rescued"]+=int(not a["success"] and z["success"])
                stat[label+" lost"]+=int(a["success"] and not z["success"])
                row[label]=[a["order"],z["order"],a["cost"],z["cost"]]
            records[name]=row
            if name=="0-026":
                r=f.at_gain(gain)
                print(name,r.rounded(),conditional_last(r,adjugate(f.cov)),row)
        print(tag,dict(stat),flush=True)
        out[tag]=dict(totals=stat,rows=records)
    save(options.out,out)
