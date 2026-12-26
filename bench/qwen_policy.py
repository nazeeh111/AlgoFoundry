"""Constrained policy and repair ranking with a fixed Qwen3 checkpoint.

All calls are independent except for caching a fixed instruction. Reversing
the rows and antisymmetrizing digit margins controls for option bias.
The model consumes the same pretrial observations as a small controller.
"""
from dataclasses import dataclass,field
from hashlib import sha256
from pathlib import Path
import argparse

from .field_agents import extract
from .frozen_qwen import Model,SHA256
from algofoundry.influence import fresh
from algofoundry.scan_search import save
from algofoundry.train_correction import clock,duration
from algofoundry.two_attempts import require

MODE="qwen3-0.6b"
PREFIX={
    "branch":("I am choosing between two ways to round a filter coefficient. "
       "I need the lower final noise. Each option has three costs, in order: "
       "forecast noise (most important), current noise, and rounding energy. "
       "Lower is better. The costs are on a 0 to 100 scale.\n"),
    "repair":("A rounded filter failed its noise limit. I can keep a decision or reverse it. "
       "I need the lower final noise. Each option has three costs, in order: "
       "estimated noise halfway to the change (most important), uphill slope, "
       "and original forecast noise. Lower is better. The costs are on a 0 to 100 scale.\n")
}
INDICES={"branch":(9,0,6),"repair":(23,24,9)}
BATCH=12


def vector(row,kind):
    """Percent-like contrasts, left cost increasing as the right choice improves."""
    return [min(100,max(0,round(50+48*int(row[j])/1_000_000))) for j in INDICES[kind]]


def prompt(left):
    def show(values):
        return ", ".join(map(str,values))
    return (f"Option 0 costs {show(left)}. Option 1 costs {show(100-v for v in left)}. "
            "The lower cost option is option ")


def translate(kind,row):
    x=vector(row,kind)
    return (prompt(x),prompt([100-z for z in x]))


def decision(logits):
    (a,b),(c,d)=logits
    return round((b-a)-(d-c),5)


class Engine:
    def __init__(self,model):
        self.model=model
        self.cache={key:model.cache(text) for key,text in PREFIX.items()}
        self.common={k:len(model.tokenize(v)) for k,v in PREFIX.items()}
        self.issued=self.padded=self.queries=0

    def score(self,kind,rows):
        require(kind in PREFIX and 1<=len(rows)<=16,"comparison batch")
        texts=[q for r in rows for q in translate(kind,r)]
        ids=[self.model.tokenize(t) for t in texts]
        require(all(self.model.tokenize(PREFIX[kind]+t)==self.model.tokenize(PREFIX[kind])+r
                    for t,r in zip(texts,ids,strict=True)),"tokenization across cache")
        logits=self.model.classify(texts,self.cache[kind])[:,:2].tolist()
        self.padded+=len(texts)*max(map(len,ids))
        self.issued+=sum(map(len,ids))
        self.queries+=len(texts)
        results=[]
        for j in range(0,len(texts),2):
            pair=logits[j:j+2]
            digest=sha256(("\n".join(PREFIX[kind]+v for v in texts[j:j+2])).encode()).hexdigest()
            results.append(dict(sha256=digest,tokens=[len(x) for x in ids[j:j+2]],
                                logits=pair,margin=decision(pair)))
        return results


@dataclass
class Agent:
    task: object
    path: tuple=()
    row: dict=field(default_factory=lambda:dict(branch=[],repair=[]))
    attempts: list=field(default_factory=list)
    flip: int|None=None

    def prefix(self):
        return self.task.split(self.path).features

    def append(self,item):
        self.row["branch"].append(dict(prefix="".join(map(str,self.path)),**item))
        self.path+=(int(item["margin"]>0),)

    def submit(self):
        t=self.task.submit(self.path)
        self.attempts.append(t)

    def repair(self,items):
        self.row["repair"]=items
        j=max(range(len(items)),key=lambda k:items[k]["margin"])
        self.flip=j
        self.path=self.path[:j]+(1-self.path[j],)

    def finish(self):
        return extract(self.task,self.attempts,dict(**self.row,flip=self.flip))


def batch(engine,tasks):
    require(1<=len(tasks)<=BATCH,"agent count")
    agents=[Agent(t) for t in fresh(tasks)]
    def complete(group):
        pending=[a for a in group if len(a.path)<a.task.h]
        while pending:
            rows=[a.prefix() for a in pending]
            for a,z in zip(pending,engine.score("branch",rows),strict=True):
                a.append(z)
            pending=[v for v in pending if len(v.path)<v.task.h]
        for a in group:
            a.submit()
    complete(agents)
    retry=[a for a in agents if not a.attempts[-1].success]
    if retry:
        rows=[r for a in retry for r in a.task.rank_rows(a.path)]
        nums=[v for j in range(0,len(rows),16) for v in engine.score("repair",rows[j:j+16])]
        index=0
        for a in retry:
            a.repair(nums[index:index+a.task.h])
            index+=a.task.h
        complete(retry)
    return [a.finish() for a in agents]


def pilot(engine):
    """Ascending simple synthetic rows, and a sanity check on exact symmetry."""
    pairs=[(2,8),(4,7),(12,23),(17,33),(21,48),(44,45),(17,45),(28,31)]
    output={}
    for kind in PREFIX:
        rows=[]
        for i,(a,b) in enumerate(pairs):
            r=[0]*27
            for k,v in zip(INDICES[kind],(a,0 if i%2 else b,b),strict=True):
                r[k]=round((v-50)*1e6/48)
            rows.append(r)
        rows.append([0]*27)
        scores=engine.score(kind,rows)
        require(scores[-1]["margin"]==0,"identical rows")
        output[kind]=[dict(features=x,**z) for x,z in zip(rows,scores,strict=True)]
    return output


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    p.add_argument("--fixtures",action="store_true")
    args=p.parse_args()
    from algofoundry.fields import suite
    from algofoundry.precision_search import prepare_problem,search
    from algofoundry.two_attempts import Task
    args.out.mkdir(parents=True,exist_ok=False)
    t0=clock()
    engine=Engine(Model(args.model))
    times=dict(load=duration(t0))
    mark=clock()
    table=pilot(engine)
    save(args.out/"checks.json",table)
    times["checks"]=duration(mark)
    for k,v in table.items():
        print(k,[s["margin"] for s in v],flush=True)
    if args.fixtures:
        tasks=[]
        for r in suite("fixtures",fixture=True):
            opt,root=prepare_problem(r["spec"])
            t=Task(opt,search(opt,root)["proof"]["bits"])
            tasks.append(t)
        mark=clock()
        records=[e for j in range(0,len(tasks),BATCH) for e in batch(engine,tasks[j:j+BATCH])]
        times["fixtures"]=duration(mark)
        save(args.out/"fixtures.json",records)
        print("tiny instruments",sum(len(v["trials"]) for v in records),"tests",flush=True)
    times.update(queries=engine.queries,padded=engine.padded,tokens=engine.issued,
                 prefix=engine.common,total=duration(t0),model=SHA256)
    save(args.timing,times)


if __name__=="__main__":
    main()
