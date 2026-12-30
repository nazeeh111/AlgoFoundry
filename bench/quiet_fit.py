"""Fit and compare priors using only the signed course. No panel access."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
from time import process_time
import json
import sys
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from algofoundry.routed import require
from algofoundry.quiet_rank import COUNT, SCALE, PROGRAMS, valid, first, Ranking
from bench.routed_train import pack

MODEL = Path("model/quiet-rank.zlib")
LOG = Path("results/routed/quiet-rank.zlib")
TRAINING = Path("results/routed/quiet-fit.zlib")


def source():
    raw = zlib.decompress(TRAINING.read_bytes())
    require(sha256(raw).hexdigest()=="a7ab9150a6ce03c5339b704742e9f991344bbbe335ffaf2b65c02e751fcf98f3",
            "changed signed course")
    for episode in json.loads(raw)["stages"]:
        n = episode["events"]
        def view(signature):
            out = [0]*6
            for mask in range(1,1<<n):
                if signature>>mask & 1 and mask.bit_count()<=3:
                    out[2*(mask.bit_count()-1)+1-mask%2] = 1
            return out
        changes = []
        for excess,x,y in episode["evidence"]:
            require(excess<=2,"excess beyond the objective")
            changes.append(tuple(i-j for i,j in zip(view(x),view(y),strict=True)))
        examples = [(j,tuple(sorted({changes[i] for i in task})))
                    for j,task in enumerate(episode["tasks"]) if isinstance(task,list)]
        yield n,examples


def fit(verbose=False):
    require(COUNT==14896,"library")
    counts = [0]*COUNT
    savings = [0]*COUNT
    versions = {}
    traces = []
    for n,examples in source():
        stage = []
        previous = Ranking(savings).choose((1<<COUNT)-1)
        transferred = 0
        for j,changes in examples:
            live = valid(changes)
            transferred += live>>previous & 1
            size = live.bit_count()
            # Round 256*N/(G+1) to nearest integer, halves upward.
            vote = (2*SCALE*COUNT+size+1)//(2*(size+1)) if size else 0
            stage.append((j,len(changes),size,vote,sha256(pack(changes)).hexdigest()))
            while live:
                i = first(live)
                savings[i] += vote
                counts[i] += 1
                live &= live-1
        versions[str(n)] = savings.copy()
        traces.append(stage)
        if verbose:
            a = savings.index(max(savings))
            b = counts.index(max(counts))
            print("after",n,"tasks",len(stage),"solvable",sum(s[2]>0 for s in stage),
                  "distinct",len(set(row[-1] for row in stage)),"frozen hits before",transferred)
            print("value leader",PROGRAMS[a],counts[a],savings[a],"frequency",PROGRAMS[b],
                  counts[b],savings[b],"different values",len(set(savings)))
    versions["frequency"] = counts
    return versions,dict(programs=sha256(pack(PROGRAMS)).hexdigest(),count=COUNT,scale=SCALE,stages=traces)


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--record",action="store_true")
    args = p.parse_args()
    if args.record:
        require(not MODEL.exists() and not LOG.exists(),"already fitted")
    begin = process_time()
    versions,history = fit(True)
    print("process seconds",round(process_time()-begin,6))
    for target,item in ((MODEL,versions),(LOG,history)):
        data = pack(item)
        if args.record:
            with target.open("xb") as dest:
                dest.write(zlib.compress(data,9))
        require(zlib.decompress(target.read_bytes())==data,"training differs")
        print(target,len(data),target.stat().st_size,sha256(data).hexdigest())
