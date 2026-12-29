"""Read the archived certificates without importing an optimizer or search engine."""
from collections import Counter,defaultdict
import csv
from fractions import Fraction as F
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from verification.response_oracle import archive
from verification.response_projection import verify,check,excess,validate_intervals
from tools.response_lock import ROOT,SEED,verify_events


def vector(entries,keys):
    law=dict.fromkeys(keys,F(0))
    seen=set()
    for t,n,d in entries:
        check(t in keys and t not in seen and all(type(v) is int for v in (t,n,d))
              and n>0 and d>0,"bad sparse vector")
        law[t]=F(n,d)
        seen.add(t)
    return law


def prices(free,table):
    check(type(free) is int and all(type(v) is int for row in table for v in row),
          "expected integer price table")
    I={j:(low,min(free,j+low)) for j,low,*_ in table}
    validate_intervals(free,I)
    check(len(I)==len(table),"duplicate time")
    return I


def unpack(free,I,record,requested):
    validate_intervals(free,I)
    _,pick,budget,mixed,policy,nature,entries=record
    check(type(pick) is int and type(budget) is int and type(mixed) is str,"bad game fields")
    q,y=vector(policy,I),vector(nature,I)
    check(sum(y.values())==1 and sum(q.values())==1,"bad game laws")
    # Each column changes only the best possible cost at one time.
    gaps={(i,j):0 if i==j else I[i][1]-I[j][0] for i in I for j in I}
    check(min(gaps.values())>=0,"invalid interval geometry")
    losses={i:max(gaps[i,j] for j in I) for i in I}
    expected=F(mixed)
    upper=max(sum(gaps[i,j]*q[i] for i in I if q[i]) for j in I)
    lower=min(sum(gaps[i,j]*y[j] for j in I if y[j]) for i in I)
    check(upper==expected==lower,"minimax gap")
    check(pick==min(I,key=lambda j:(losses[j],I[j][0],-j)) and
          budget==losses[pick],"deterministic limit")
    laws={}
    for j,distribution,proof in entries:
        check(type(j) is int and j in requested and j not in laws,"duplicate or incorrect proposal")
        law=vector(distribution,I)
        departure=verify(free,I,{i:F(int(i==j)) for i in I},budget,law,vector(proof,I))
        check(departure==1-law[j],"changed mass")
        laws[j]=law
    check(requested==set(laws),"missing certificate")
    return q,losses,laws


def audit():
    original=archive(ROOT/"panel.zlib",mb=32)
    verify_events(SEED.read_text().strip(),original)
    counts,records=archive("results/response/projection.zlib")
    check(len(original)==256 and len(records)==214,"coverage")
    active={r[0]:r for r in records}
    check(len(active)==214,"duplicate instrument")
    summaries=defaultdict(Counter)
    totals=Counter()
    for spec,versions in original:
        tag=spec[0]
        _,prior,opt,_,table,runs=versions[0]
        f=prior[0]
        check(len(runs)==22,"comparison coverage")
        check(type(opt) is int and all(type(x) is int for x in prior),"invalid baseline")
        I=prices(f,table)
        if I:
            requested={plan[0][0] for plan in runs.values()}
            record=active.pop(tag)
            q,losses,laws=unpack(f,I,record,requested)
            pick=record[1]
            bills={j:min(f,p) for j,l,p,*_ in table}
            check(all(I[t][0]<=v<=I[t][1] for t,v in bills.items()),"bad prices")
            totals.update(active=1,laws=len(laws),guaranteed=int(any(u!=f for l,u in I.values())))
        for mode,(obs,_,stages) in runs.items():
            check(all(type(t) is int for t in obs+stages[0]),"invalid policy record")
            stats=Counter(cases=1,free=f,best=opt,raw_reads=stages[0][0])
            if I:
                t=obs[0]
                check(stages[0][0]==bills[t],"changed first program")
                hard=pick if losses[t]>losses[pick] else t
                value=sum(bills[i]*mass for i,mass in laws[t].items() if mass)
                stats.update(raw_regret=losses[t],hard_changes=int(t!=hard),hard_reads=bills[hard],
                       new_changes=1-laws[t][t],new_reads=value,new_regret=excess(f,I,laws[t]),
                       deterministic_limit=losses[pick],mixed_limit=F(record[3]),
                       pure_reads=bills[pick],mixed_reads=sum(bills[i]*q[i] for i in I if q[i]))
                if mode=="final":
                    totals.update(wins=int(value<bills[t]),losses=int(value>bills[t]),
                           hard_wins=int(bills[hard]<bills[t]),hard_losses=int(bills[hard]>bills[t]))
            else:
                check(not obs and stages[0][0]==f==opt,"unused purchase")
                stats.update(hard_reads=f,new_reads=f,pure_reads=f,mixed_reads=f)
            for group in ("fixed",tag.split("-")[0]):
                summaries[group,mode].update(stats)
    check(not active and dict(totals)==counts,"certificate totals")
    columns={"cases","free","best","raw_reads","raw_regret","hard_changes","hard_reads",
             "new_changes","new_reads","new_regret","deterministic_limit","mixed_limit",
             "pure_reads","mixed_reads"}
    check(len(summaries)==110,"missing comparisons")
    with Path("results/response/projection.csv").open() as stream:
        for row in csv.DictReader(stream):
            stats=summaries.pop((row.pop("group"),row.pop("method")))
            check(set(row)==columns,"missing columns")
            for k,v in row.items():
                check(round(F(stats[k]),6)==F(v),("total mismatch",k))
    check(not summaries,"unreported totals")
    print("Certified without the optimizer",dict(totals))
    print("110 rows, 1,540 numeric cells verified")


if __name__=="__main__":
    audit()
