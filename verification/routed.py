"""Reconstruct arithmetic observations, weight updates and the universal comparison graph.

Standard library only. This file imports neither the trainer nor the decoder.
"""
from argparse import ArgumentParser
from collections import Counter
from functools import lru_cache
from itertools import product
from pathlib import Path
import json
import zlib

ROOT=Path("results/routed")
FEATURES=["empty","A","B","AB","C","AC","BC","ABC"]


def check(condition,message):
    if not condition:
        raise ArithmeticError(message)


def pack(value):
    return (json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def archive():
    decoder=zlib.decompressobj()
    blob=decoder.decompress((ROOT/"training.zlib").read_bytes(),2**20)
    check(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail,"unexpected archive")
    data=json.loads(blob)
    check(pack(data)==blob,"noncanonical bytes")
    return data


def partitions(target):
    for b,c in product(range(3),repeat=2):
        row=[0,0,0]
        row[target]=1
        row[b]+=2
        row[c]+=4
        yield tuple(row)


LEFT=tuple(partitions(0))
RIGHT=tuple(partitions(1))


def universe():
    """Try two special symbols and private filler symbols, without assuming a score exists.

    Two distinct patterns of event locations conflict iff every site can show
    an identical symbol in both patterns. A subset matches itself. For distinct
    subsets the same special symbol must have both corresponding membership bits.
    Exchangeability reduces the test to target at site zero versus site one.
    """
    conflicts={tuple(sorted({(1<<i)|(1<<j) for i,j in zip(a,b,strict=True) if i!=j}))
               for a in LEFT for b in RIGHT}
    masks=range(1,256)
    # Eliminate single symbols already permitting a conflict.
    possible=[m for m in masks if not any(all(m&v==v for v in tests) for tests in conflicts)]
    pairs=set()
    for x,y in product(possible,repeat=2):
        if x==y or x&y&1:
            continue
        if not any(x>>a&1 and y>>b&1 for a,b,c in LEFT):
            continue
        if not any(all(x&v==v or y&v==v for v in tests) for tests in conflicts):
            pairs.add((x,y))
    return pairs


def realize(x,y):
    """A finite book for which this comparison is necessary, plus a legal input."""
    table=tuple(({8} if x>>i&1 else set())|({9} if y>>i&1 else set()) or {i} for i in range(8))
    check(len(table[0])==1,"multiple quiet symbols")
    a,b,c=next(row for row in LEFT if 8 in table[row[0]] and 9 in table[row[1]])
    return table,(a,b,c),(8,9,min(table[c]))


def ranks(mask,pairs):
    """Peel the lowest available level. Return None for cyclic constraints."""
    todo={(a&mask,b&mask) for a,b in pairs}
    if any(a==b for a,b in todo):
        return None
    nodes={x for e in todo for x in e}
    values={}
    depth=0
    while nodes:
        minimal=nodes-{x for x,y in todo}
        if not minimal:
            return None
        for x in minimal:
            values[x]=depth
        nodes-=minimal
        todo={(x,y) for x,y in todo if y in nodes}
        depth+=1
    return values


def height(mask,pairs):
    result=ranks(mask,pairs)
    return 0 if result is None else 1+max(result.values())


def symbols(triple):
    letters=[{0}]
    for t in triple:
        letters.extend([{s+t for s in a}|{s-t for s in a} for a in letters])
    return letters


def emit(values,routing,signs):
    return [sum(c*a for j,c,a in zip(routing,signs,values,strict=True) if j==i) for i in range(3)]


def observation_check(values,entry):
    check(entry["values"]==list(values),"wrong source")
    alphabet=symbols(values)
    overlap=any(all(alphabet[i]&alphabet[j] for i,j in zip(lhs,rhs,strict=True))
                for lhs in LEFT for rhs in RIGHT)
    def validate(site,sign,z):
        check(len(site)==len(sign)==3 and set(site)<={0,1,2} and set(sign)<={1,-1}
              and emit(values,site,sign)==z,"invalid trajectory")
    if overlap:
        z,(left,u),(right,v)=entry["collision"]
        validate(left,u,z)
        validate(right,v,z)
        check(left[0]!=right[0] and "edges" not in entry,"false collision")
        return set()
    def symbol(x):
        return sum(2**i for i,group in enumerate(alphabet) if x in group)
    needed={(symbol(x),symbol(y)) for i,j,_ in LEFT for x in alphabet[i] for y in alphabet[j]}
    actual=set()
    for a,b,site,sign,rival,z in entry["edges"]:
        validate(site,sign,z)
        check(rival in {0,1,2}-{site[0]} and symbol(z[site[0]])==a and symbol(z[rival])==b,
              "wrong pair evidence")
        actual.add((a,b))
    check("collision" not in entry and actual==needed and len(actual)==len(entry["edges"]),"pair census")
    return actual


def difference(x,y,mask):
    return tuple(int(bool(x&m&mask))-int(bool(y&m&mask)) for m in (1,2,4,8,16,32,64,128))


def policies(data):
    blocks=data["blocks"]
    check(len(blocks)==3 and data["limit"]==256,"course shape")
    curriculum=[]
    for limit,chunk in zip((2,3,4),blocks,strict=True):
        examples={}
        domain=[v for v in product(range(1,limit+1),repeat=3) if limit==2 or limit in v]
        for v,entry in zip(domain,chunk,strict=True):
            examples[v]=observation_check(v,entry)
        curriculum.append(examples)
    zero=[0]*8
    schedules={
        "two":([0],None),"three":([0,1],"two"),"final":([0,1,2],"three"),
        "two_alone":([0],None),"three_alone":([1],None),"final_alone":([2],None),
        "pooled":([0,1,2],None),"no_replay":([2],"three"),"early_last":([0,2],None),
        "middle_last":([1,2],None),"dense":([0,1,2],None),
        "fixed_1":([0],None),"fixed_2":([1],"fixed_1"),"fixed_3":([2],"fixed_2")}
    P=data["policies"]
    check(set(P)==set(schedules)|{"initial"} and set(data["search"])==set(schedules),"policies")
    check(P["initial"]==dict(mask=0,subsets=FEATURES,weights=zero),"initial weights")
    order=sorted(range(256),key=lambda m:(bin(m).count("1"),m))
    for name,(stages,parent) in schedules.items():
        plan=data["search"][name]
        start=P[parent]["weights"] if parent else zero
        check(plan["groups"]==stages and plan["initial"]==start,"exposure or warmth")
        pairs=set().union(*(v for j in stages for v in curriculum[j].values()))
        selected=P[name]["mask"]
        sequence=[255] if name=="dense" else ([P["final"]["mask"]] if name.startswith("fixed_")
                  else order[:order.index(selected)+1])
        for expected,(mask,action,history) in zip(sequence,plan["rounds"],strict=True):
            check(expected==mask,"mask priority")
            if mask!=selected:
                # No update cap is reached on the recorded course.
                edges={(a&mask,b&mask) for a,b in pairs}
                check(action=="cycle" and len(history)>=2 and history[0]==history[-1]
                      and all(edge in edges for edge in zip(history,history[1:])),"invalid rejection")
                continue
            check(action=="accepted" and len(history)<=256,"unverified hypothesis")
            w=[v if (mask//(2**i))%2 else 0 for i,v in enumerate(start)]
            steps={q:difference(*q,mask) for q in sorted(pairs)}
            for old,a,b,after in history:
                score,d,pair=min((sum(v*k for v,k in zip(w,t,strict=True)),t,p) for p,t in steps.items())
                check(pair==(a,b) and old==score<=0,"wrong mistake")
                w=[v+k for v,k in zip(w,d,strict=True)]
                check(w==after,"wrong weight update")
            check(all(sum(v*k for v,k in zip(w,t,strict=True))>0 for t in steps.values()),"training error")
            check(P[name]==dict(mask=mask,subsets=FEATURES,weights=w),"wrong checkpoint")
        check(sequence[-1]==selected,"selection")
    check(Path("model/routed.json").read_bytes()==pack(P["final"]),"released weights")
    return curriculum


def errors(w,pairs):
    table=[sum(c for j,c in enumerate(w) if s>>j&1) for s in range(256)]
    return sorted([x,y] for x,y in pairs if table[x]<=table[y])


# Columns of the inverse of the five margin inequalities at mask 31.
DUAL=((-1,0,0,0,0),(-2,0,-1,0,-1),(-1,1,-1,1,0),
      (-2,1,-1,1,-1),(0,1,0,0,0))
FACETS=((-1,0,1,0,1),(0,0,-1,-1,0),(0,0,-1,0,1),
        (0,0,1,1,-1),(0,1,0,-1,0))


def teaching(pairs,source):
    def dot(a,b):
        return sum(x*y for x,y in zip(a,b,strict=True))
    check(all(dot(a,b)==int(i==j) for i,a in enumerate(DUAL) for j,b in enumerate(FACETS)),"basis")
    diff={difference(a,b,31)[:5] for a,b in pairs}
    certificate=[]
    for v in sorted(diff):
        coeff=tuple(dot(v,h) for h in DUAL)
        check(min(coeff)>=0 and max(coeff)>0,"insufficient teaching set")
        check([dot(col,coeff) for col in zip(*FACETS,strict=True)]==list(v),"wrong expansion")
        certificate.append([v,coeff])
    # Source task cover of the five independent margins.
    required=set(FACETS)
    taught={k:{difference(a,b,31)[:5] for a,b in v}&required for k,v in source.items()}
    teaches=[(2,1,4),(2,4,1),(3,1,1)]
    check(set.union(*(taught[k] for k in teaches))==required,"insufficient tasks")
    check(not any(v|w==required for v in taught.values() for w in taught.values()),"two tasks suffice")
    # Omitting one basis direction permits zero margin there and positive margins elsewhere.
    for i in range(5):
        w=[sum(row[j] for k,row in enumerate(DUAL) if k!=i) for j in range(5)]
        check([dot(w,f) for f in FACETS]==[int(k!=i) for k in range(5)],"redundant margin")
    return certificate


def report(data):
    curriculum=policies(data)
    sources={k:v for b in curriculum for k,v in b.items()}
    train=set().union(*sources.values())
    pairs=universe()
    check(train<=pairs and len(pairs)==752 and len(train)==103,"signature domains")
    masks={str(i):[height(i,train),height(i,pairs)] for i in range(256)}
    check(all(bool(a)==bool(b) for a,b in masks.values()),"mask feasibility")
    minimal=[int(k) for k,(a,b) in masks.items() if b and int(k).bit_count()==5]
    check(len(minimal)==8 and not any(int(k).bit_count()<5 and b for k,(a,b) in masks.items()),
          "minimal masks")
    check(min(b for a,b in masks.values() if b)==5 and all(masks[str(i)][1]==6 for i in minimal),
          "level counts")
    records={}
    for label,P in data["policies"].items():
        w=P["weights"]
        fails=errors(w,pairs)
        records[label]=[len(fails),len(errors(w,train)),fails[:1]]
    check(not records["final"][0],"universal failure")
    heights=[k for k,(e,u) in masks.items() if e!=u]
    return dict(cases=len(sources),valid=sum(bool(v) for v in sources.values()),
                observed=len(train),universal=len(pairs),feasible=sum(b>0 for a,b in masks.values()),
                differences=len({difference(x,y,255) for x,y in pairs}),minimum=minimal,drift=heights,
                masks=masks,checks=records,basis=teaching(pairs,sources))


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true")
    result=report(archive())
    raw=pack(result)
    target=ROOT/"audit.json"
    if parser.parse_args().record:
        with target.open("xb") as out:
            out.write(raw)
    check(target.read_bytes()==raw,"audit differs")
    print({k:v for k,v in result.items() if k not in ("checks","masks","basis")})
    for key,row in result["checks"].items():
        print(key,*row)
    print(len(result["basis"]),"exact nonnegative expansions")
