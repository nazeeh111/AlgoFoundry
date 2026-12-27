"""Compile the affordable pilot-sample search. Never read beyond 96 observations."""
from itertools import islice
from .rice_codec import ORDER,errors,parameter,reduced
from .rice_summary import check


def endpoints(samples):
    rows=[]
    for chunk in (samples[:48],samples[48:]):
        table=[]
        for rule in ORDER:
            folded=list(errors(chunk,rule))
            absolute=sum((u+1)//2 for u in folded)
            table.append((absolute,parameter(folded)[0]))
        rows.append(table)
    return [[(p[k],q[k]) for p,q in zip(*rows,strict=True)] for k in (0,1)]


def sweep(scores,unit):
    """Exact first two affine scores, breaking ties by rule number."""
    start=0
    high=2*unit
    gradients=[v-u for u,v in scores]
    while start<=high:
        value=[a*(high-start)+b*start for a,b in scores]
        best=sorted(ORDER,key=value.__getitem__)
        first,second=best[:2]
        stop=high
        for pos,j in enumerate(best[1:]):
            i=second if pos else first
            gap=value[j]-value[i]-int(j<i)
            rate=gradients[i]-gradients[j]
            if rate>0:
                stop=min(stop,start+gap//rate)
        check(start<=stop<=high,"affine comparison")
        yield stop,first,second
        start=stop+1


def chart(values,unit=32768):
    raw=list(islice((x for x in values if x is not None),96))
    check(len(raw)==96 and type(unit) is int and unit>0,"pilot")
    x=dict(mean=100*sum(raw)//len(raw),smallest=min(raw),largest=max(raw),
           spread=100*sum(abs(i-j) for i,j in zip(raw,raw[1:]))//95)
    _,samples=reduced(raw)
    table={}
    ranges=[]
    for metric in endpoints(samples):
        spans=[]
        for last,i,j in sweep(metric,unit):
            spans.append([last,table.setdefault(i,len(table)),table.setdefault(j,len(table))])
        ranges.append(spans)
    return dict(unit=unit,features=x,ranges=ranges,programs=list(table))
