"""Count unresolved lines, all allowed portfolios and paired decisions."""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction
from itertools import combinations
from math import comb
from pathlib import Path

from algofoundry.screen import canonical,evidence
from algofoundry.scan_search import read,save
from algofoundry.convex import require
from .line_trial import observe,doubled,corpus,SCHEDULE

PRIMARY="k2-5"


def compare(rows,name,other):
    # Positive means a query avoided by the final four-rule model.
    diff=[int(r[other][0] is None)-int(r[name][0] is None) for r in rows]
    w=diff.count(1)
    l=diff.count(-1)
    p=Fraction(sum(comb(w+l,j) for j in range(w,w+l+1)),2**(w+l))
    return dict(wins=w,losses=l,ties=diff.count(0),p=str(p),saved=w-l,
                positive=w>l and p<Fraction(1,20))


def leaderboard(masks,total,count):
    def side(items):
        result=[]
        for collection in combinations(items,count):
            hits=0
            for b in collection:
                hits|=b
            result.append(hits)
        return result
    lower,upper=[side(v) for v in masks]
    freq=Counter(total-(l|u).bit_count() for l in lower for u in upper)
    return dict(candidates=sum(freq.values()),best=min(freq),worst=max(freq),
                mean=str(Fraction(sum(i*v for i,v in freq.items()),sum(freq.values()))),
                histogram=sorted(freq.items()))


def collect(folder,clocks):
    votes=read(folder/"votes.json")
    truth=read(folder/"endpoints.json")
    ticks=read(clocks)
    require(set(votes)==set(truth)==set(ticks["calls"]),"missing records")
    groups={}
    source=canonical()
    tables={}
    for key,line in corpus():
        family=key.split("-")[0]
        for tag,entry in zip(SCHEDULE,[line,doubled(line)],strict=True):
            name=key+"-"+tag
            item=observe(entry)
            records=groups.setdefault(family+"-"+tag,[])
            masks=tables.setdefault(family+"-"+tag,{r:0 for r in source})
            for r in source:
                if evidence(r,item):
                    masks[r]|=1<<len(records)
            records.append(name)
    require(set(k for part in groups.values() for k in part)==set(votes),"incomplete roster")
    scores={}
    for group,keys in groups.items():
        rows=[votes[k] for k in keys]
        good=sum(truth[k][1]<truth[k][0] for k in keys)
        arms={}
        for mode in rows[0]:
            unresolved=[k for k in keys if votes[k][mode][0] is None]
            arms[mode]=dict(queries=len(unresolved),tests=sum(row[mode][1] for row in rows),
                        inferred_better=sum(row[mode][0] is True for row in rows),
                        inferred_other=sum(row[mode][0] is False for row in rows))
        pairs={k:compare(rows,PRIMARY,k) for k in arms if k!=PRIMARY}
        m=tables[group]
        boards=[leaderboard([[v for r,v in m.items() if r[-1]*s>0] for s in (1,-1)],
                            len(keys),q) for q in (1,2,3)]
        require(all(arms[f"k{i}-5"]["queries"]>=b["best"] for i,b in enumerate(boards,1)),
                "lower than hindsight best")
        scores[group]=dict(count=len(keys),improved=good,tied=sum(truth[k][1]==truth[k][0] for k in keys),
                           pairs=pairs,arms=arms,portfolios=boards)
    def passes(names,tags):
        return all(scores[d+"-"+s]["pairs"][name]["positive"] for d in ("digits","air")
                   for s in tags for name in names)
    verdict=dict(experience=passes(("secants","synthetic"),("unit",)),
                 cumulative=passes(("secants","synthetic","k2-1","k2-3"),("unit",)),
                 shift=passes(("secants","synthetic"),("double",)))
    effort={k:v for k,v in ticks.items() if k!="calls"}
    # These are isolated measurements. Combining them is an estimate.
    for k in ("cpu","wall"):
        effort[k]={mode:sum(ticks["calls"][j][mode][k] for j in votes)
                   for mode in ticks["calls"][next(iter(votes))]}
        effort[k+"_additional"]={name:sum(ticks["calls"][j]["reference"][k] for j in votes
                                if votes[j][name][0] is None) for name in votes[next(iter(votes))]}
    return dict(groups=scores,decision=verdict),effort


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True,type=Path)
    p.add_argument("--timing",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--effort",required=True,type=Path)
    args=p.parse_args()
    report,effort=collect(args.input,args.timing)
    save(args.out,report)
    save(args.effort,effort)
    print(report["decision"])
