"""Fit the order of binary experiments directly to their cost of certification."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from math import gcd
from pathlib import Path

from algofoundry.train_correction import clock,duration,read,save
from algofoundry.trial_priority import schedule,DIM,FIELDS
from algofoundry.trial_curves import TrainingEpisode,curve
from algofoundry.two_attempts import require
from .centering_data import digest,GROUPS
from .center_budget import reveal

SCALE=16384
EDGE=4*SCALE
SOURCE="cost0"
TIE="pilot"


def groups(rows,salt,families):
    """Keep all profiles from a single instrument in one episode."""
    out=[]
    used=set()
    for family in families:
        blocks={}
        for i,r in enumerate(rows):
            name,profile=r["key"].rsplit("-",1)
            if name.split("-")[0]==family:
                blocks.setdefault(name,{})[profile]=i
        def key(name):
            return sha256(f"{salt}/{name}".encode()).digest(),name
        names=sorted(blocks,key=key)
        require(names and len(names)%4==0,"incomplete layouts")
        for start in range(0,len(names),4):
            subset=[blocks[name][profile] for name in names[start:start+4]
                    for profile in ("uniform","unequal","shift")]
            require(not used.intersection(subset) and len(set(subset))==12,"repeated inputs")
            used.update(subset)
            out.append(subset)
    require(len(used)==len(rows),"missing inputs")
    return out


def normalize(w):
    div=gcd(*w) or 1
    return [k//div for k in w]


def line(weights,axis):
    require(1<=axis<DIM and len(weights)==DIM,"axis")
    scale=max(map(abs,weights)) or 1
    return [v*SCALE for v in weights],[scale*int(k==axis) for k in range(DIM)]


def choice(data,weights):
    result=[]
    for axis,segments in enumerate(data,1):
        for lo,hi,charge in segments:
            if lo<=0<=hi:
                pos=0
            else:
                pos=(lo+hi)//2
            result.append((charge,int(pos!=0),lo-hi,axis,pos))
    best,_,_,axis,pos=min(result)
    offset,direction=line(weights,axis)
    learned=normalize([a+b*pos for a,b in zip(offset,direction,strict=True)])
    return dict(weights=learned,charge=best,axis=axis,tick=pos)


def step(episodes,weights):
    stats=Counter()
    table=[]
    for axis in range(1,DIM):
        base,direction=line(weights,axis)
        events=defaultdict(int)
        for e in episodes:
            effects,counts=e.changes(base,direction,-EDGE,EDGE)
            for j,v in effects.items():
                events[j]+=v
            stats.update(counts)
        segments=list(curve(events,-EDGE,EDGE))
        table.append(segments)
        print("axis",axis,len(segments),min(v for _,_,v in segments),
              sum(len(e.cache) for e in episodes),stats['traces'],stats['offers'],flush=True)
    stats["unique_states"]=sum(len(e.cache) for e in episodes)
    return dict(choice(table,weights),curves=table,stats=dict(stats))


def source(root):
    rows=read(root/"traces.json")
    inputs=read(root/"inputs.json")
    require(len(rows)==len(inputs)==816 and all(t["source"]==digest(r)
            for t,r in zip(rows,inputs,strict=True)),"training statements")
    labels=[list(x.values()) for x in reveal(inputs,rows)]
    require(sum(map(len,labels))==16699,"price count")
    ids=groups(rows,SOURCE,GROUPS)
    return rows,labels,ids


def train(root,out,timing):
    stamp=clock()
    rows,labels,ids=source(root)
    costs=[duration(stamp)]
    weights=[0]*DIM
    episodes=[]
    stages=[]
    for m in (18,36,52,68):
        stamp=clock()
        while len(episodes)<m:
            i=len(episodes)
            g=ids[i]
            e=TrainingEpisode([schedule(rows[j]) for j in g],[labels[j] for j in g],f"{TIE}/{i}")
            episodes.append(e)
        result=step(episodes,weights)
        weights=result["weights"]
        stages.append(dict(result,episodes=m,prices=sum(len(e.vectors) for e in episodes)))
        costs.append(duration(stamp))
        print(m,weights,result["charge"],result["stats"],costs[-1],flush=True)
    doc=dict(schedule=ids,source=digest(rows),responses=digest(labels),features=FIELDS,
             scale=SCALE,edge=EDGE,stages=stages)
    save(out,doc)
    save(timing,dict(source=digest(doc),work=costs))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/centering"))
    for name in ("out","timing"):
        p.add_argument("--"+name,type=Path,required=True)
    train(**vars(p.parse_args()))
