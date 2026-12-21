"""Development only. Directly propose one filter at the old known depth."""
from collections import Counter
from pathlib import Path
from fractions import Fraction as F
import argparse
from .round_space import Request,exchange
from .rounding import frame,proposal,FIXED
from .round_model import Actor
from .scan_search import read,save
from .scan import check


def known(tag):
    directory=Path("results/section-"+("source" if tag=="derivative" else "panel"))
    for path in sorted(directory.glob("*-*.json")):
        data=read(path)
        s=data["spec"]
        k=s["k"]
        task="derivative" if not s["future"] else "forecast" if len(s["future"])==1 else "block"
        if task!=tag:
            continue
        spec=Request(task,k,s["n"]-k,noise=tuple(s["noise"]),tolerance=s["tolerance"])
        gain=1<<(data["result"]["result"]["bits"] if task=="derivative" else data["bits"])
        opt=exchange(spec)
        real=F(data["real"] if task=="derivative" else data["geometry"]["norm"])
        check(opt.real==real,"mismatched reference optimum")
        yield path.stem,opt,gain,frame(opt)


def policies(src):
    rules={z:z for z in FIXED}
    for file in sorted(src.glob("*-*.json")):
        row=read(file)
        for step,w in row["checkpoints"].items():
            if row["mode"]=="learn" or int(step)==row["steps"]*3:
                rules[f"{file.stem}-{step}"]=Actor(w)
    return rules


def run(src,out,tags):
    actors=policies(src)
    report={}
    for tag in tags:
        log={}
        counts=Counter()
        for key,opt,C,f in known(tag):
            actual={}
            for name,rule in actors.items():
                p=proposal(opt,f,C,rule)
                actual[name]=[p["cost"],p["order"]]
                counts[name]+=int(p["success"])
            log[key]=dict(gain=C,real=str(opt.real),limit=str(opt.limit),outcomes=actual)
        report[tag]=dict(scores=dict(counts),rows=log)
        print(tag,len(log),counts.most_common(),flush=True)
    if out:
        save(out,report)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--src",type=Path,required=True)
    p.add_argument("--out",type=Path)
    p.add_argument("--tags",nargs="+",default=("forecast","block","derivative"))
    run(**vars(p.parse_args()))
