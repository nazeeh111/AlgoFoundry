"""Check the retrospective cover moves without running the flow algorithm.

Use integer bit masks over rivals. For the largest task there are only
15 optional labels. The checker can enumerate every useful group locally.
"""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
import json
import runpy


m=runpy.run_path(str(Path(__file__).with_name("minimum_log.py")))
check,raw=m["check"],m["raw"]


def read(path):
    return json.loads(path.read_bytes())


def profiles(terms):
    """For every subset of this task's labels find the first and second
    new failure sets. They are represented as two integers indexed by row.
    """
    labels=sorted(set().union(*terms))
    bits={a:1<<i for i,a in enumerate(labels)}
    check(len(bits)<=15,"local enumeration limit")
    lists=[(sum(bits[a] for a in z),v) for z,v in terms.items()]
    first=[0]*(1<<len(bits))
    second=[0]*len(first)
    for k,(a,b) in lists:
        first[k]|=a
        second[k]|=b
    for i in bits.values():
        for j in range(i,len(first)):
            if j&i:
                first[j]|=first[j-i]
                second[j]|=second[j-i]
    check(all(not (b&~a) for a,b in zip(first,second,strict=True)),"non-nested levels")
    return bits,first,second


def events(source,history):
    cases,groups=m["load"](source/"retained.json")
    receipt,mandatory,optima,winner=m["certify"](cases,groups)
    names=list(cases)
    actual=read(source/"measured.json")
    labels=[]
    forced=[]
    options=[]
    indices=[]
    for k,record in zip(names,actual,strict=True):
        check(record["key"]==k,"different task order")
        t=cases[k]
        paths={}
        t.sealed=False
        for code,c in record["trials"]:
            path=tuple(map(int,code))
            check(path not in paths and len(path)==t.h,"invalid label")
            t.allowed[path]=c<=t.opt+t.budget
            check(t.trial(path)["cost"]==c,"incorrect counterfactual cost")
            if path in mandatory[k]:
                forced.append(len(labels))
            elif not t.allowed[path]:
                options.append(len(labels))
            paths[path]=len(labels)
            labels.append((k,code,t.allowed[path]))
        indices.append(paths)
        t.sealed=True
    check(forced==history["mandatory"] and options==history["optional"],"different search variables")
    lookup={a:j for j,a in enumerate(options)}
    rivals=history["rivals"]
    check(len(set(map(tuple,rivals)))==len(rivals),"duplicate rival")
    paid=[]
    gains=[Counter() for _ in names]
    for j,(x,y,i) in enumerate(rivals):
        check(0<=x<=65535 and 0<=y<=65535 and -1<=i<len(names) and not winner(x,y),
              "rival in a winning region")
        paid.append(optima[names[i] if i>=0 else None][0]+1)
    represented=0
    layers=[defaultdict(lambda:[0,0]) for _ in names]
    for i,(key,task) in enumerate(cases.items()):
        for j,(x,y,skip) in enumerate(rivals):
            if i==skip:
                continue
            extra=set()
            level=0
            for path in task.candidates(x,y):
                entry=indices[i][path]
                if labels[entry][2]:
                    break
                if entry in lookup:
                    extra.add(lookup[entry])
                if extra:
                    layers[i][frozenset(extra)][level]|=1<<j
                    level+=1
                    gains[i][j]+=1
                    represented+=1
                else:
                    paid[j]-=1
        if (i+1)%200==0:
            print(i+1,"task maps",flush=True)
    check(min(paid)>0 and max(map(lambda r:sum(r.values()),gains))==history["depth"],"row deficits")
    return labels,paid,[profiles(z) for z in layers],receipt,represented


def replay(rows,due,plan,single):
    """At each step verify the proposed group and exclude a better density.

    A task's previous maximum remains an upper bound unless that task
    itself received a label. No flow or LP library is used.
    """
    sizes=list(due)
    pending=sum(sizes)
    check(pending==plan["demand"],"wrong total credit")
    need=sum(1<<j for j,b in enumerate(sizes) if b)
    twice=sum(1<<j for j,b in enumerate(sizes) if b>=2)
    chosen=[0]*len(rows)
    maxima=[None]*len(rows)
    observed=set()
    tested=0
    for task,group,gain,balance in plan["steps"]:
        check(group and gain>0 and (not single or len(group)==1),"invalid purchase")
        rate=Fraction(gain,len(group))
        for i,(labels,first,second) in enumerate(rows):
            s=chosen[i]
            if i!=task and maxima[i] is not None and maxima[i]<=rate:
                continue
            rest=len(first)-1-s
            def value(k):
                # If one unit remains and S has already earned level one,
                # the next prefix can still score the last available unit.
                return ((first[s|k]&~first[s]&need).bit_count()+
                        (second[s|k]&~second[s]&(twice|(first[s]&need))).bit_count())
            num,den=0,1
            add=rest
            while add:
                if not single or add&(add-1)==0:
                    k=value(add)
                    n=add.bit_count()
                    tested+=1
                    if k*den>num*n:
                        num,den=k,n
                add=(add-1)&rest
            maxima[i]=Fraction(num,den)
            check(maxima[i]<=rate,"higher density available")
        labels,first,second=rows[task]
        old=chosen[task]
        check(not observed.intersection(group) and len(set(group))==len(group),"repeated label")
        observed.update(group)
        s=old|sum(labels[a] for a in group)
        chosen[task]=s
        maxima[task]=None
        claimed=0
        for mask in (first[s]&~first[old],second[s]&~second[old]):
            # These profiles include later rounds. Charge only live rivals.
            mask&=need
            while mask:
                bit=mask&-mask
                mask^=bit
                k=bit.bit_length()-1
                if sizes[k]:
                    sizes[k]-=1
                    claimed+=1
                    if sizes[k]<2:
                        twice&=~bit
                    if sizes[k]==0:
                        need&=~bit
        pending-=claimed
        check(claimed==gain and pending==balance,"incorrect greedy gain")
    check(not any(sizes) and len(observed)==plan["paid"] and len(plan["steps"])==plan["rounds"],
          "incomplete greedy cover")
    return sorted(observed),tested


def run(src,base):
    history=read(base/"history.json")
    labels,paid,rows,receipt,represented=events(src,history)
    out={}
    for name in ("individual","joint"):
        n=0
        checks=[]
        for step in history["history"]:
            n+=step["added"]
            if not step["added"]:
                break
            selected,count=replay(rows,paid[:n],step[name],name=="individual")
            checks.append((n,len(selected),count))
            print(name,"rivals",n,"extra",len(selected),"local subsets",count,flush=True)
        check(n==len(paid),"rival count")
        keep=sorted(history["mandatory"]+[history["optional"][j] for j in selected])
        check(keep==history["selected"][name],"stored solution differs")
        doc=read(base/(name+".json"))
        saved=[(t["task"],p,ok) for t in doc for p,ok in t["observed"]]
        check(saved==[labels[q] for q in keep],"stored labels differ")
        truth=read(base/(name+"-check.json"))
        check(all(raw(truth[k])==raw(receipt[k]) for k in
                  ("fit_digest","winning_pairs","fits","full","on_winners","optimal_values")),
              "different audit")
        out[name]=checks
    return dict(labels=len(labels),rivals=n,prerequisites=represented,max_labels=max(len(q[0]) for q in rows),
                checks=out,fit_digest=receipt["fit_digest"])


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,default=Path("results/minimum-log"))
    p.add_argument("--folder",type=Path,default=Path("results/cover-history"))
    p.add_argument("--out",type=Path,required=True)
    options=p.parse_args()
    result=run(options.source,options.folder)
    with options.out.open("xb") as out:
        out.write(raw(result))
