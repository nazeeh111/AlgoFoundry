"""Independently reconstruct the action library and every integer reward."""
from collections import Counter
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import sys
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from verification.routed_quiet import read, check, pack

ACTIONS = tuple(sorted((w for w in product(range(-2,3),repeat=6) if any(x%2 for x in w)),
                       key=lambda w:(sum(map(abs,w)),-w[0],w[1],-w[2],w[3],-w[4],w[5])))


def unpack(path):
    stream = zlib.decompressobj()
    raw = stream.decompress(Path(path).read_bytes(),300000)
    check(stream.eof and not stream.unused_data and not stream.unconsumed_tail,"archive shape")
    obj = json.loads(raw)
    check(pack(obj)==raw,"canonical encoding")
    return obj


def lessons(history):
    for layer in history["stages"]:
        features = layer["symmetry"]["groups"][:6]
        def view(word):
            flags = [int(any(word>>i & 1 for i in g)) for g in features]
            return flags+[0]*(6-len(flags))
        index = [tuple(a-b for a,b in zip(view(x),view(y),strict=True))
                 for _,x,y in layer["evidence"]]
        yield [(j,tuple(sorted(set(index[t] for t in task))))
               for j,task in enumerate(layer["tasks"]) if type(task) is list]


def positive(w,d):
    a,b,c,e,f,g = w
    return d[0]*a+d[1]*b+d[2]*c+d[3]*e+d[4]*f+d[5]*g>0


def derive(history,model,log):
    data = list(lessons(history))
    actions = len(ACTIONS)
    check(actions==log["count"]==14896 and sha256(pack(ACTIONS)).hexdigest()==log["programs"]
          and log["scale"]==256,"library")
    check(set(model)=={"2","3","4","frequency"},"unexpected heads")
    unique = sorted({ds for block in data for _,ds in block})
    directions = sorted({d for ds in unique for d in ds})
    bits = {v:1<<i for i,v in enumerate(directions)}
    names = [sum(bits[d] for d in ds) for ds in unique]
    # Transpose the training implementation. Each program here has a bit
    # vector of inequalities it satisfies, rather than the other way around.
    solved = {ds:[] for ds in unique}
    for j,w in enumerate(ACTIONS):
        yes = sum(bits[d] for d in directions if positive(w,d))
        for mask,ds in zip(names,unique,strict=True):
            if yes & mask == mask:
                solved[ds].append(j)
    rewards,counts = [0]*actions,[0]*actions
    for k,(block,trace) in enumerate(zip(data,log["stages"],strict=True),2):
        check(len(block)==len(trace),"trace shape")
        # Independent rounding via integer division with remainder.
        possible = 0
        for (j,ds),row in zip(block,trace,strict=True):
            size = len(solved[ds])
            possible += bool(size)
            q,r = divmod(256*actions,size+1)
            increment = (q+(2*r>=size+1)) if size else 0
            check(row==[j,len(ds),size,increment,sha256(pack(ds)).hexdigest()],"incorrect reward")
        for ds,times in Counter(v for _,v in block).items():
            for j in solved[ds]:
                rewards[j] += times*((512*actions//(len(solved[ds])+1)+1)//2)
                counts[j] += times
        check(rewards==model[str(k)],"incorrect value head")
        print("Stage",k,len(block),"examples",possible,"with programs",len(set(rewards)),"weights")
    check(counts==model["frequency"],"incorrect frequency head")
    print(len(unique),"distinct training sets",len(directions),"distinct directions")


if __name__=="__main__":
    derive(read()[1],unpack("model/quiet-rank.zlib"),unpack("results/routed/quiet-rank.zlib"))
