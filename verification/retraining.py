"""Rebuild exact two-coordinate fits from private logs without importing the learner.

An independent solver expands policy cells by intersecting inequalities for
each ordered pair of measured paths, including the tie-breaking rule. It
replays the original experiment order. The solver can do more arithmetic
than the trainer. Physical computations are cached within a cohort only.
"""
from hashlib import sha256
from itertools import chain
from pathlib import Path
import json
import runpy

omitted=runpy.run_path(str(Path(__file__).with_name("omissions.py")))
audit=omitted["audit"]
helper=omitted["helper"]
read,check,Replay,identity=(omitted[k] for k in ("read","check","Replay","identity"))
boxes,scan,weight_step=(helper[k] for k in ("boxes","scan","weight_step"))
START=dict(branch=[int(i==9) for i in range(19)],priority=[int(i==9) for i in range(27)],scale=1)
PROBE=dict(branch=[int(i==18) for i in range(19)],priority=[int(i==5) for i in range(27)],scale=1)


def save(path,record):
    with path.open("x") as file:
        json.dump(record,file,sort_keys=True,separators=(",",":"))
        file.write("\n")


def ordered_digest(obj):
    return sha256(json.dumps(obj,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def point(group,x,y):
    cost=seen=0
    for l,h,u,v,c,k in group:
        if l<=x<=h and u<=y<=v:
            cost+=c
            seen+=k
    check(0<=cost<=2 and seen in (0,1),"inconsistent partition")
    return cost,seen


def priority(t,book):
    bad=sum(t.trial(p)["rank"] is not None for p in book)
    return -bad,len(book)-bad,-t.h if book else 0


def inject(t,book,w,limit):
    calls=0
    for path in t.run(w):
        calls+=1
        v=t.trial(path)
        book.setdefault(path,None)
        if limit<1 or v["rank"] is None:
            break
    return calls


def reveal(t,book,skip):
    return [dict(path="".join(map(str,p)),coords=t.trial(p)["coords"],cost=t.trial(p)["cost"])
            for p in list(book)[skip:]]


def extra(cases,before,books):
    return {str(i):reveal(t,b,length) for i,(t,length,b) in
            enumerate(zip(cases,before,books,strict=True)) if len(b)>length}


def complete(cases,books,base,end):
    """Simulate the learner, including when the retry must remain unpriced."""
    groups=[list(boxes(c,b,base,end)) for c,b in zip(cases,books,strict=True)]
    ceiling=2*len(cases)
    history=[]
    calls=0
    while True:
        answer=scan(chain.from_iterable(groups))
        x,y=answer["x"],answer["y"]
        w=weight_step(base,end,x,y)
        log=dict(answer,boxes=sum(map(len,groups)),upper=ceiling,requested=0,fresh=0)
        history.append(log)
        if answer["least"]==len(cases):
            return w,answer,history,calls
        lower=answer["loss"]
        needed=[j for j,g in enumerate(groups) if not point(g,x,y)[1]]
        check(len(needed)+answer["least"]==len(cases) and lower<=ceiling,"resolution count")
        for i in sorted(needed,key=lambda j:priority(cases[j],books[j])):
            t,b=cases[i],books[i]
            start=len(b)
            lower-=point(groups[i],x,y)[0]
            calls+=inject(t,b,w,ceiling-lower)
            groups[i]=list(boxes(t,b,base,end))
            lower+=point(groups[i],x,y)[0]
            log["requested"]+=1
            log["fresh"]+=len(b)-start
            check(len(b)>start,"no new trials")
            if lower>ceiling:
                break
        else:
            ceiling=lower


def cold(cases,stages,removed=None):
    """Refit all 15 stages from scratch, with a new private log for each run."""
    selected=[]
    log=[]
    actual=[]
    w=START
    check(len(stages)==15,"training history length")
    for k,families in enumerate(helper["GROUPS"],1):
        for i,t in enumerate(cases):
            if i!=removed and t.doc["spec"]["family"] in families:
                selected.append(t)
                log.append({})
        for j in range(3):
            base=w
            end=PROBE if not j else helper["derive"](selected,dict(enumerate(log)))[0]
            w,cert,_,_=complete(selected,log,base,end)
            event={m:cert[m] for m in ("x","y","count","loss")}
            event.update(stage=k,model=identity(w),measured=sum(map(len,log)))
            check(event==stages[len(actual)],"training divergence at omission "+
                    str(removed)+" update "+str(len(actual)+1))
            actual.append(event)
    check(selected==[t for j,t in enumerate(cases) if j!=removed],"unexpected curriculum")
    return w,log,(base,end,cert)


def recheck(cases,original,start,end,record):
    if end==start:
        check(record==dict(same=True,calls=0,new={}),"spurious interpolation")
        return start,0
    books=[b.copy() for b in original]
    w,cert,batches,calls=complete(cases,books,start,end)
    additions=extra(cases,list(map(len,original)),books)
    expected=dict(same=False,calls=calls,direction=identity(end),chosen=w,certificate=cert,
                  batches=batches,new=additions)
    check(record==expected,"restored fit or query transcript differs")
    return w,sum(map(len,additions.values()))


def check_contacts(cases,original,section,scores,detail):
    """Check every disclosed label and omission directly on the common grid."""
    start,end,cert=section
    books=[b.copy() for b in original]
    new=detail["new"]
    for key,rows in new.items():
        i=int(key)
        for item in rows:
            p=audit["trace"](cases[i],item)
            check(p not in books[i],"redundant observation")
            books[i][p]=None
    count=sum(map(len,new.values()))
    check(extra(cases,list(map(len,original)),books)==new and
          sum(x["fresh"] for x in detail["rounds"])==count,"omission diagnostic charge")
    groups=[list(boxes(t,b,start,end)) for t,b in zip(cases,books,strict=True)]
    summary,shape,records=audit["correct"](groups,None)
    base,*rest=records
    x,y=base["chosen"]
    check((x,y,base["loss"],sum(base["counts"]))==
          (cert["x"],cert["y"],cert["loss"],cert["count"]),"wrong base optimum")
    expected=[]
    for i,alt in enumerate(rest):
        loss,known=point(groups[i],x,y)
        d=base["loss"]-alt["loss"]
        check(known and loss<=d<=2,"wrong leave-one-out scores")
        expected.append(dict(index=i,loss=loss,gap=d-loss,first_failed=loss>0,
                 moved=base["chosen"]!=alt["chosen"],overlap=alt["counts"][d]))
    check(expected==scores,"gap ranking inputs")
    return count


def tally(cases,w):
    records=[omitted["trial"](case,w) for case in cases]
    first=sum(int(r[0]["success"]) for r in records)
    both=sum(int(r[-1]["success"]) for r in records)
    return dict(first=first,both=both,loss=2*len(cases)-first-both,trials=sum(map(len,records)))
