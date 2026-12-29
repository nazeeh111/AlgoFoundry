"""Post hoc one-purchase robustness comparison on all 256 exposed primary cases.

Compute probabilities and payoffs as exact rationals, with no sampling. Check
an independent dual witness for every distinct instrument and proposed row.
Changing the proposal is the only intervention. No learned parameter changes.
"""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from decimal import Decimal,localcontext
from fractions import Fraction as F
from io import StringIO
from pathlib import Path
import csv
import sys
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from algofoundry.response_regret import one
from algofoundry.response_projection import deterministic,project
from tools.response_lock import ROOT,SEED,canonical,require,verify_events
from verification.response_oracle import archive
from verification.response_panel import RULES,FAMILIES
from verification.response_projection import excess,verify,witness


OUTPUT=Path("results/response")
FIELDS=("cases","free","best","raw_reads","raw_regret","hard_changes","hard_reads",
        "new_changes","new_reads","new_regret","deterministic_limit","mixed_limit",
        "pure_reads","mixed_reads")


def decimal(x):
    with localcontext() as context:
        context.prec=32
        return format(Decimal(x.numerator)/Decimal(x.denominator),".6f").rstrip("0").rstrip(".")


def sparse(values):
    return [[i,q.numerator,q.denominator] for i,q in sorted(values.items()) if q]


def policy_table(free,I,targets):
    """Build the laws before seeing the actual prices. Targets are individual proposals."""
    pure,loss=deterministic(free,I)
    limit=loss[pure]
    minimax=one(free,I)
    laws={}
    for j in sorted(targets):
        prior={i:F(int(i==j)) for i in I}
        require(excess(free,I,prior)==loss[j],"deterministic risk")
        revised=project(free,I,prior,limit)
        proof=witness(free,I,prior,limit,revised)
        change=verify(free,I,prior,limit,revised,proof)
        require(change==1-revised[j] and excess(free,I,revised)==limit,"projection")
        fallback=j if loss[j]==limit else pure
        laws[j]=(fallback,change,revised,proof)
    return pure,loss,minimax,laws


def summarize(panel):
    result=defaultdict(Counter)
    certificates=[]
    num=Counter()
    for spec,trials in panel:
        family=spec[0].split("-")[0]
        _,baseline,optimum,_,table,runs=trials[0]
        free=baseline[0]
        I={t:(lo,min(free,t+lo)) for t,lo,*_ in table}
        require(len(I)==len(table) and set(runs)==set(RULES),"coverage")
        if not I:
            require(free==optimum and all(not v[0] for v in runs.values()),"inert case")
            for mode in RULES:
                for k in ("fixed",family):
                    r=result[k,mode]
                    r["cases"]+=1
                    for key in ("free","best","raw_reads","hard_reads","new_reads","pure_reads","mixed_reads"):
                        r[key]+=free
            continue
        targets={v[0][0] for v in runs.values()}
        pure,loss,mix,laws=policy_table(free,I,targets)
        limit=loss[pure]
        certificates.append([spec[0],pure,limit,str(mix.regret),sparse(mix.policy),
                             sparse(mix.adversary),[[j,sparse(q),sparse(w)] for j,(_,_,q,w) in laws.items()]])
        num.update(active=1,laws=len(laws),guaranteed=int(any(u<free for l,u in I.values())))
        price={t:min(free,c) for t,l,c,*_ in table}
        require(all(I[t][0]<=v<=I[t][1] for t,v in price.items()),"price outside interval")
        def expectation(q):
            return sum(price[t]*p for t,p in q.items() if p)
        best_mix=expectation(mix.policy)
        for mode,(observed,proof,specs) in runs.items():
            j=observed[0]
            hard,change,law,_=laws[j]
            cost=expectation(law)
            require(price[j]==specs[0][0] and cost>=optimum and change<=int(hard!=j),"bad score")
            if mode=="final":
                num.update(wins=int(cost<price[j]),losses=int(cost>price[j]),
                           hard_wins=int(price[hard]<price[j]),hard_losses=int(price[hard]>price[j]))
            for group in ("fixed",family):
                result[group,mode].update(cases=1,free=free,best=optimum,raw_reads=price[j],
                    raw_regret=loss[j],hard_changes=int(hard!=j),hard_reads=price[hard],
                    new_changes=change,new_reads=cost,new_regret=limit,deterministic_limit=limit,
                    mixed_limit=mix.regret,pure_reads=price[pure],mixed_reads=best_mix)
    out=StringIO()
    writer=csv.writer(out,lineterminator="\n")
    writer.writerow(["group","method",*FIELDS])
    for group in ("fixed",*FAMILIES):
        for mode in RULES:
            row=result[group,mode]
            require(row["cases"]==(256 if group=="fixed" else 64),"group count")
            writer.writerow([group,mode,*[decimal(row[k]) for k in FIELDS]])
    return out.getvalue().encode(),canonical([dict(num),certificates])


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--record",action="store_true")
    args=p.parse_args()
    panel=archive(ROOT/"panel.zlib",mb=32)
    verify_events(SEED.read_text().strip(),panel)
    table,witnesses=summarize(panel)
    report=OUTPUT/"projection.csv"
    data=OUTPUT/"projection.zlib"
    if args.record:
        require(not report.exists() and not data.exists(),"refusing to replace results")
        with report.open("xb") as fp:
            fp.write(table)
        with data.open("xb") as fp:
            fp.write(zlib.compress(witnesses,9))
    require(report.read_bytes()==table and canonical(archive(data))==witnesses,"different results")
    print("Verified",len(panel),"instruments and",len(RULES),"policies")
    print(archive(data)[0])
    print(table.decode().splitlines()[0])
    for line in table.decode().splitlines()[1:]:
        if line.split(",")[1]=="final":
            print(line)


if __name__=="__main__":
    main()
