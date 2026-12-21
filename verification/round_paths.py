"""Check all eight agent paths, including scores after nonzero rewards.

Recompute counts and rewards at a prefix from the completed trajectories.
The independent signal reader checks the coordinates and terminal costs.
"""
from fractions import Fraction as F
from math import factorial,sqrt
from random import Random
import numpy as np

PORTFOLIO=("tournament","smallest","exposed","worst","minimax","mean","easiest","first")
PRIORS={"uniform":None,"initial":"learn-0-101","middle":"learn-192-101","final":"learn-288-101",
        "short":"short-2","tournament":"tournament"}


def prior(name,node,models):
    n=len(node.labels)
    label=PRIORS[name]
    if label is None or n==1:
        return [1/n]*n
    if name in ("short","tournament"):
        j=node.choose(label,models)
        return [(.5 if j==i else 0)+.5/n for i in range(n)]
    w=models[label]
    hidden=np.tanh(np.dot(node.x,w["matrix"])+w["bias"])
    logits=np.dot(hidden,w["out"])+np.dot(node.x,w["direct"])
    z=np.rint(logits*1.e6)*.5e-6
    values=np.exp(z-max(z))
    return list(values/values.sum())


def check(ok,msg):
    if not ok:
        raise ValueError(msg)


def replay(key,doc,root,records,seed,models):
    rng=Random(f"{seed}/orders/{key}")
    check(set(records)==set(PRIORS)|{"portfolio","random"},"agents")
    gain=1<<doc["bits"]
    real=F(doc["real"])*gain
    slack=real*F(doc["spec"]["tolerance"])
    decisions=0
    for name,run in records.items():
        trials=[]
        seen=set()
        weights={}
        check(len(run["history"])==min(8,factorial(len(root.labels))),"number of proposals")
        for i,row in enumerate(run["history"]):
            path=tuple(row["order"])
            if name=="random":
                candidate=tuple(rng.sample(root.labels,len(root.labels)))
                while candidate in seen:
                    candidate=tuple(rng.sample(root.labels,len(root.labels)))
                check(path==candidate,"wrong random order")
            node=root
            for j,label in enumerate(path):
                if name=="portfolio":
                    k=0 if len(node.labels)==1 else node.choose(PORTFOLIO[i],models)
                    check(label==node.labels[k],"portfolio priority")
                elif name in PRIORS:
                    prefix=path[:j]
                    if prefix not in weights:
                        weights[prefix]=prior(name,node,models)
                    subset=[(order[j],reward) for order,reward in trials if order[:j]==prefix]
                    limit=factorial(len(node.labels)-1)
                    def score(k):
                        value=[r for u,r in subset if u==node.labels[k]]
                        count=len(value)
                        if count>=limit:
                            return -1.
                        mean=sum(value)/count if count else 0.
                        return round(mean+1.4*weights[prefix][k]*sqrt(len(subset)+1)/(count+1),12)
                    winner=max(range(len(node.labels)),key=score)
                    check(node.labels[winner]==label and score(winner)>=0,
                          f"wrong tree priority at {key} {name} trial {i} step {j}")
                    decisions+=len(node.labels)>1
                if j+1<len(path):
                    node=node.take(node.labels.index(label))
            check(name=="portfolio" or path not in seen,"repeated path")
            trials.append((path,1/(1+float((row["cost"]-real)/slack))))
            seen.add(path)
        expected=len(weights) if name in PRIORS else sum(len(p) for p,y in trials)
        check(run["nodes"]==expected,"node count")
    return decisions
