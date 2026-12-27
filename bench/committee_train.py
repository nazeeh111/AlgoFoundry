"""Reconstruct and select every candidate line of the experiment-order learner."""
from argparse import ArgumentParser
from hashlib import sha256
from math import gcd
from pathlib import Path
from subprocess import run
from algofoundry.committee import INPUTS
from algofoundry.train_correction import save,clock,duration
from algofoundry.two_attempts import require
from .committee_data import training


STEPS=(-32,-16,-8,-4,-2,-1,1,2,4,8,16,32)
SIZES=(18,18,16,16,12,42,42)
LABELS=("heat","aperture","wave","fringe","pilot","pm25","dewpoint")
MODES=("growing","linear","support","fresh","static","reversed","permuted")


def proposal(before,i,j,step):
    weights={(a,b):u*8 for a,b,u in before}
    x=max([1]+[abs(u) for _,_,u in before])
    weights[i,j]=weights.get((i,j),0)+step*x
    common=gcd(*weights.values()) or 1
    return [[a,b,u//common] for (a,b),u in sorted(weights.items()) if u]


def candidates(before,field,mode):
    yield 0,0,0,before
    for j in range(1,16 if mode=="static" else len(INPUTS)):
        if mode=="support" and j<16:
            continue
        terms=[(0,j)]
        if field and mode not in ("static","linear","support"):
            terms.append((min(field,j),max(field,j)))
        for a,b in terms:
            for m in STEPS:
                yield a,b,m,proposal(before,a,b,m)


def source_levels(lessons):
    """Read the serialized episode headers in the same order as the trainer."""
    lines=iter(lessons.splitlines())
    count=int(next(lines))
    require(count==sum(SIZES),"expected full history")
    levels=[]
    for _ in range(count):
        _,_,index=next(lines).split()
        levels.append(int(index))
        _,tests,actions,cuts=map(int,next(lines).split())
        for _ in range(tests+actions+cuts+1):
            next(lines)
    require(not list(lines) and tuple(levels.count(i) for i in range(7))==SIZES,
            "unrecognized lesson order or size")
    return levels


def selection(log,mode,lessons):
    it=iter(log.splitlines())
    field=0
    before=[]
    stages=[]
    levels=source_levels(lessons)
    if mode=="reversed":
        levels=[6-i for i in levels]
    for t in range(7):
        if mode=="fresh":
            field=0
            before=[]
        roster=[x for x,z in enumerate(levels) if (z==t if mode=="fresh" else z<=t)]
        header=next(it).split()
        require(header[0]=="level","expected update")
        step,n,tried,states,visits,maximum,chosen,a,b,tick,k,*terms=map(int,header[1:])
        require(step==t and n==len(roster) and len(terms)==3*k,"level inputs")
        trials=[]
        best=None
        for i,j,v,weights in candidates(before,field,mode):
            label,*fields=next(it).split()
            u,w,h,*paid=map(int,fields)
            require(label=="curve" and (u,w,h)==(i,j,v) and len(paid)==n and min(paid)>0,"curve")
            key=(sum(paid),int(v!=0),len(weights),int(i!=0),len(INPUTS)*i+j,abs(v),v)
            if best is None or key<best[0]:
                best=key,len(trials),weights
            trials.append([i,j,v,paid])
        index=best[1]
        require(len(trials)==tried and chosen==best[0][0] and trials[index][:3]==[a,b,tick] and
                [x for row in best[2] for x in row]==terms,"different training decision")
        stages.append(dict(episodes=roster,queries=chosen,trial=index,weights=best[2],trials=trials,
                           previous=sum(trials[0][3]),states=states,visits=visits,largest=maximum))
        before=best[2]
        if tick:
            field=b
    require(next(it)=="OK" and not list(it),"incomplete training record")
    return dict(mode=mode,sources=list(LABELS),features=list(INPUTS),format=1,
                observations=sha256(lessons).hexdigest(),unit=10000,stages=stages)


def export(lessons,mode,log,clocks,out,timing):
    record=selection(log.read_text(),mode,lessons.read_bytes())
    elapsed=[]
    for line in clocks.read_text().splitlines():
        if not line.startswith(mode+" "):
            continue
        tag,index,n,count,cost,sign,price,i,j,tick,seconds=line.split()
        stage=record["stages"][len(elapsed)]
        require(tag==mode and int(index)==len(elapsed) and sign=="->" and len(stage["episodes"])==int(n)
                and stage["trials"][stage["trial"]][:3]==list(map(int,(i,j,tick)))
                and (stage["states"],stage["previous"],stage["queries"])==tuple(map(int,(count,cost,price))),
                "clock mismatch")
        elapsed.append(float(seconds))
    require(len(elapsed)==7 and all(0<x<1e6 for x in elapsed),"bad clock")
    save(out,record)
    save(timing,dict(summary=sha256(out.read_bytes()).hexdigest(),cpu=elapsed))
    print(mode,record["stages"][-1]["queries"],record["stages"][-1]["weights"],sum(elapsed),flush=True)


def learn(driver,folder,mode,prefix=""):
    require(all(c.isalnum() or c in "-_." for c in prefix),"invalid run prefix")
    folder.mkdir(parents=True,exist_ok=True)
    lessons=folder/(prefix+"lessons.txt")
    stamp=clock()
    training(lessons)
    prep=duration(stamp)
    log=folder/(prefix+mode+".cost")
    times=folder/(prefix+mode+".trace")
    start=clock()
    with lessons.open("rb") as data,log.open("xb") as dest,times.open("xb") as writer:
        run([str(driver.resolve()),mode],stdin=data,stdout=dest,stderr=writer,check=True)
    wall=duration(start)["wall"]
    export(lessons,mode,log,times,folder/(prefix+mode+".json"),folder/(prefix+mode+"-clock.json"))
    print("preparation",prep,"fit wall seconds",wall)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--driver",type=Path,required=True)
    p.add_argument("--folder",type=Path,required=True)
    p.add_argument("--mode",choices=MODES,default="growing")
    p.add_argument("--prefix",default="",help="optional name prefix for temporary records")
    learn(**vars(p.parse_args()))
