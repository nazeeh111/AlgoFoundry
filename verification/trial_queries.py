"""Reconstruct all priority features, action columns, online costs and updates."""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from io import StringIO
from math import gcd,isqrt
from pathlib import Path
import runpy
from subprocess import run

p=runpy.run_path(str(Path(__file__).with_name("trial_proofs.py")))
check,read,raw,token=(p[k] for k in ("check","read","raw","token"))
names=("intercept ambiguity multiplicity first second first_length second_length "
       "first_component second_component first_both appears_both first_rank "
       "second_rank first_share solid runs").split()
UNIT=10000
LIMIT=65536
LENGTHS=(18,36,52,68)


def compute(row):
    """Derive the features by collecting the sets of ticks for each letter."""
    length=2*row["unit"]+1
    pieces=defaultdict(list)
    ids=set()
    for geom,chart in enumerate(row["ranges"]):
        lo=0
        for hi,i,j in chart:
            check(i!=j and lo<=hi<length,"bad schedule")
            ids.update([i,j])
            for side,letter in enumerate((i,j)):
                stack=pieces[letter,side,geom]
                if stack and stack[-1][1]==lo:
                    stack[-1]=(stack[-1][0],hi+1)
                else:
                    stack.append((lo,hi+1))
            lo=hi+1
        check(lo==length,"truncated chart")
    n=len(ids)
    check(ids==set(range(n)) and len(row["ranges"])==2,"invalid labels")
    def ranges(letter,side):
        return [b-a for t in range(2) for a,b in pieces[letter,side,t]]
    first=[ranges(j,0) for j in range(n)]
    other=[ranges(j,1) for j in range(n)]
    first_count=list(map(sum,first))
    other_count=list(map(sum,other))
    def rank(counts,x):
        return UNIT//(1+sorted(counts,reverse=True).index(x))
    def root(a,b):
        return isqrt(UNIT**2*a//b)
    result=[]
    for j in range(n):
        a,b=first_count[j],other_count[j]
        x,y=max(first[j],default=0),max(other[j],default=0)
        c=sum(int(bool(pieces[j,0,k])) for k in range(2))
        d=sum(int(bool(pieces[j,0,k] or pieces[j,1,k])) for k in range(2))
        total=2*length
        result.append([UNIT,(n-2)*UNIT//(n+2),root(a+b,total),a*UNIT//total,b*UNIT//total,
                       root(a,total),root(b,total),root(x,length),root(y,length),
                       UNIT if c==2 else 0,UNIT if d==2 else 0,rank(first_count,a),
                       rank(other_count,b),a*UNIT//(a+b),(x+y)*UNIT//(a+b),
                       UNIT//(len(first[j])+len(other[j]))])
    return result


def pack_episode(stream,rows,labels,seed,stage):
    points=[(i,j) for i,y in enumerate(labels) for j in range(len(y))]
    ordinal={x:i for i,x in enumerate(points)}
    def key(r):
        return sha256((seed+"/tie/%s/%s"%r).encode()).hexdigest(),r
    rank={x:j for j,x in enumerate(sorted(points,key=key))}
    positions=[]
    unit=rows[0]["unit"]
    for g in range(2):
        starts=sorted({0}|{end+1 for r in rows for end,_,_ in r["ranges"][g]})
        for a,b in zip(starts,starts[1:]):
            t=sorted([a,b-1,unit])[1]
            positions.append((abs(unit-t),g,t))
    print(stage,len(rows),len(points),len(positions),file=stream)
    for r in rows:
        print(*(r["features"][k] for k in p["v"]["SENSORS"]),file=stream)
    for i,(r,table) in enumerate(zip(rows,labels,strict=True)):
        for j,(answer,features) in enumerate(zip(table,compute(r),strict=True)):
            print(int(answer),rank[i,j],*features,file=stream)
    for _,g,t in sorted(positions):
        pairs=[]
        for i,r in enumerate(rows):
            _,a,b=next(span for span in r["ranges"][g] if span[0]>=t)
            pairs.extend([ordinal[i,a],ordinal[i,b]])
        print(*pairs,file=stream)


def sweep(executable,rows,labels,groups,weights,boundaries=LENGTHS):
    stream=StringIO()
    print(len(weights),len(groups),file=stream)
    for w in weights:
        check(len(w)==16 and all(type(a) is int and abs(a)<=2**28 for a in w),"score overflow")
        print(*w,file=stream)
    for i,g in enumerate(groups):
        stage=next(k for k,n in enumerate(boundaries) if i<n)
        pack_episode(stream,[rows[j] for j in g],[labels[j] for j in g],"pilot/"+str(i),stage)
    result=run([str(executable.resolve())],text=True,input=stream.getvalue(),check=True,
               capture_output=False,stdout=-1)
    lines=result.stdout.splitlines()
    check(len(lines)==1+15*len(weights),"missing priority line")
    counts=[0]*len(weights)
    saved=[[] for w in weights]
    for k,line in enumerate(lines[1:]):
        s,axis,count,*body=map(int,line.split())
        check((s,axis)==(k//15,k%15+1) and len(body)%2==0,"misaligned output")
        counts[s]+=count
        check(body[:1]==[-LIMIT] and body[-2:]==[LIMIT+1,0],"domain mismatch")
        segs=[[body[i],body[i+2]-1,body[i+1]] for i in range(0,len(body)-2,2)]
        check(all(a<=b and q>0 for a,b,q in segs),"invalid charges")
        saved[s].append(segs)
    return saved,counts,int(lines[0])


def update(data,start):
    low=min(q for series in data for _,_,q in series)
    choices=[]
    for axis,series in enumerate(data,1):
        for a,b,q in series:
            if q==low:
                pos=0 if a<=0<=b else a+(b-a)//2
                choices.append((bool(pos),-(b-a+1),axis,pos))
    _,_,axis,t=min(choices)
    weights=[16384*v for v in start]
    weights[axis]+=t*max([1]+[abs(q) for q in start])
    unit=gcd(*weights) or 1
    return dict(axis=axis,tick=t,charge=low,weights=[v//unit for v in weights])


def check_results(rows,labels,doc,clock,executable):
    check(doc["features"]==names and doc["source"]==token(rows) and
          doc["responses"]==token(labels) and doc["scale"]==16384 and doc["edge"]==LIMIT,"input")
    check(token(doc)==clock["source"] and len(clock["work"])==5,"receipt")
    for t in clock["work"]:
        p["validate_time"](t)
    groups=p["partition"](rows,"cost0",p["FAMILIES"])
    check(doc["schedule"]==groups and len(groups)==68,"episodes")
    stages=doc["stages"]
    check([e["episodes"] for e in stages]==list(LENGTHS),"coverage")
    starts=[[0]*16]+[s["weights"] for s in stages[:-1]]
    # A later line is interpreted as trained only after the preceding
    # choice, including its tie decision, has been checked.
    lines,counts,solves=sweep(executable,rows,labels,groups,starts)
    summary=[]
    for n,stage,curves,start,count in zip(LENGTHS,stages,lines,starts,counts,strict=True):
        check(stage["curves"]==curves,"query cost mismatch")
        result=update(curves,start)
        check(result=={k:stage[k] for k in result},"wrong update")
        num=sum(len(labels[j]) for g in groups[:n] for j in g)
        check(stage["prices"]==num,"training labels")
        summary.append(dict(result,episodes=n,prices=num,ordered_traces=count,
                            pieces=sum(map(len,curves)),settings=15*(2*LIMIT+1)))
    check(stages[-1]["stats"]["unique_states"]==solves,"inconsistent failed subsets")
    return dict(source=token(doc),stages=summary,solves=solves,
                episode_settings=sum(LENGTHS)*15*(2*LIMIT+1))


def main(root,source,timing,out,executable):
    rows,labels=p["inputs"](root)
    report=check_results(rows,labels,read(source),read(timing),executable)
    with out.open("xb") as f:
        f.write(raw(report))
    print(report)


if __name__=="__main__":
    q=ArgumentParser(description=__doc__)
    q.add_argument("--root",type=Path,default=Path("results/centering"))
    for field in ("source","timing","out","executable"):
        q.add_argument("--"+field,type=Path,required=True)
    main(**vars(q.parse_args()))
