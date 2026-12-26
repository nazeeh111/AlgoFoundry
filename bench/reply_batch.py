"""Expand a measurement batch until all answer branches settle.

The learner has no endpoint oracle in this task. It observes numerical
summaries at a path or branches on both possible outcomes. Certified
outcomes and unpriced measurement vectors may be shared between branches.
"""
from argparse import ArgumentParser
from itertools import product
from pathlib import Path

from algofoundry.anticipate import PrefixModel
from algofoundry.close_deletions import close
from algofoundry.screen import measure,canonical,Gate
from algofoundry.trace_fit import learn
from algofoundry.train_correction import prepare,read,save
from algofoundry.two_attempts import Segment,START,EXPLORE,require


class Need(Exception):
    """A path with a price that the available summaries cannot determine."""


def survey(batch):
    keys=[r["task"] for r in batch]
    tasks=[prepare(dict(key=k,spec=r["geometry"]["spec"],bits=r["geometry"]["bits"]))
           for k,r in zip(keys,batch,strict=True)]
    section=Segment(START,EXPLORE)
    models=[PrefixModel(t.h,t.split,section) for t in tasks]
    cache=[{} for _ in tasks]
    gate=Gate(canonical())
    extras=[]
    unknown=[]
    def tag(i,p):
        return keys[i],"".join(map(str,p))
    def measure_label(i,p):
        if p not in cache[i]:
            decision,_=gate.evaluate(measure(tasks[i],p))
            cache[i][p]=decision
            if decision is None:
                unknown.append((i,p))
        return cache[i][p]
    def one(answers):
        def label(i,p):
            if p not in cache[i]:
                extras.append(tag(i,p))
            y=measure_label(i,p)
            if y is not None:
                return y
            if (i,p) not in answers:
                raise Need(i,p)
            return answers[i,p]
        books=[{p:m.predict(p,label(i,p)) for p,y in b.items() if y is not None or (i,p) in answers}
               for i,(b,m) in enumerate(zip(cache,models,strict=True))]
        def ask(i,x,y):
            return models[i].run(x,y,lambda p:label(i,p))
        result,trace=learn(books,ask,capped=True)
        fits,history=close(books,ask)
        return dict(answers=[(*tag(i,p),y) for (i,p),y in answers.items()],
                    full=result._asdict(),probes=len(extras),
                    fits=[(v.loss,v.chosen,v.counts,v.omitted_loss) for v in fits],
                    added_rounds=len(trace)+len(history)-2)
    completed=[]
    def branch(answers):
        try:
            result=one(answers)
        except Need as e:
            for v in (True,False):
                branch({**answers,e.args:v})
        else:
            completed.append(result)
    for i,r in enumerate(batch):
        for code in r["paths"]:
            measure_label(i,tuple(map(int,code)))
    initial=tuple(unknown)
    for assignment in product((True,False),repeat=len(initial)):
        branch(dict(zip(initial,assignment,strict=True)))
    require(all(not t.log and not t.submissions and not t.feedback for t in tasks),"unplanned price")
    return dict(extras=extras,worlds=completed)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--batch",type=Path,default=Path("results/measurement-model/batch.json"))
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    result=survey(read(args.batch))
    args.out.mkdir(parents=True,exist_ok=False)
    save(args.out/"decisions.json",result)
    save(args.out/"additional.json",result["extras"])
    print(len(result["worlds"]),"branches",len(result["extras"]),"additional vectors")
