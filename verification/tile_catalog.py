"""Reconstruct input identities and prove the entire chart using endpoints."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from math import prod
from pathlib import Path
from random import Random
from subprocess import run
import json

FIXTURE="development-1417729"
U=1<<15


def check(ok,why):
    if not ok:
        raise ValueError(why)


def parse(file):
    b=file.read_bytes()
    data=json.loads(b)
    check((json.dumps(data,separators=(",",":"),sort_keys=True,allow_nan=False)+"\n").encode()==b,
          "noncanonical file "+str(file))
    return data


def token(obj):
    return sha256((json.dumps(obj,separators=(",",":"),sort_keys=True)+"\n").encode()).hexdigest()


def write(path,data):
    if not path.exists():
        with path.open("x") as f:
            print(json.dumps(data,sort_keys=True,separators=(",",":")),file=f)
    check(token(parse(path))==token(data),"different receipt")


def integer_tree(x):
    if type(x) is list:
        return all(map(integer_tree,x))
    if type(x) is dict:
        return all(map(integer_tree,x.values()))
    return type(x) is int


def schema(row,cal):
    check(set(row)=={"kind","n","weights","extra","size","capacity","targets","programs",
                    "features","unit","ranges"} and integer_tree([v for k,v in row.items()
                                                                  if k!="kind"]),"row schema")
    check(set(cal)=={"power","entries","dyadic","best","failed","witness","counts","path"}
          and integer_tree([v for k,v in cal.items() if k!="failed"])
          and type(cal["failed"]) is list and all(type(x) is bool for x in cal["failed"]),
          "charge schema")


def specifications(seed):
    if seed==FIXTURE:
        generator=Random(1417729)
        for k in range(64):
            family=("line","ball")[k//32]
            n=generator.choice(range(28,61,8))
            d=generator.randint(4,7)
            w=[1]+sorted(generator.sample(range(2,1+n//3),d-1))
            yield "%s-%02d"%(family,(k//8)%4),family,n,w,1-k%2
        return
    check(len(seed)==40 and all(t in "0123456789abcdef" for t in seed),"seed")
    for kind,limits in [("rotor",range(64,129,16)),("cross",[120,160,192,240,288])]:
        unique=set()
        for k in range(256):
            name="%s-%02d"%(kind,k//8)
            j=k%8
            for z in range(4096):
                def field(label):
                    text="/".join(map(str,[seed,name,j,z,label]))
                    return int.from_bytes(sha256(text.encode()).digest(),"big")
                n=limits[field("radius")%5]
                if k<128:
                    ranks=[(field("rank%d"%i),i) for i in range(2,17)]
                    values=[1]+[i for _,i in sorted(ranks)[:3+field("width")%3]]
                else:
                    pool=[2,3,4,5,8,13]
                    values=[1,1]+[pool[field("w%d"%i)%6] for i in range(5+field("width")%3)]
                values.sort()
                key=n,tuple(values)
                if key not in unique:
                    unique.add(key)
                    break
            else:
                raise AssertionError("unresolved draw")
            yield name,kind,n,values,int(j in (0,2,4,6))


def menus(family,n,w,capacity):
    def effort(i,x):
        return {"line":w[i]*x,"ball":w[i]*x**2,"rotor":w[i]*sum(range(x+1)),
                "cross":1+w[i]*x}[family]
    limits=[]
    for i in range(len(w)):
        h=0
        while effort(i,h+1)<=n:
            h+=1
        limits.append(h)
    result=[]
    for b in (0,1):
        # Merge the individual axes' admissible transitions by their total order.
        events=sorted((effort(i,j+b),i if b else -i,i)
                      for i,h in enumerate(limits) for j in range(1,h+1))
        r=[1]*len(w)
        path=[tuple(r)]
        for _,_,axis in events:
            r[axis]+=1
            if prod(r)>capacity:
                break
            path.append(tuple(r))
        result.append(path)
    return result,limits


def verify_chart(row,paths,h):
    check(row["unit"]==U and len(row["ranges"])==len(row["targets"])==2,"two charts")
    v=row["size"]
    cap=row["capacity"]
    w=row["weights"]
    check(1<<(row["extra"]+(v-1).bit_length())==cap,"capacity")
    check(row["features"]=={"smallest":min(w),"largest":max(w),
          "mean":sum(w)*100//len(w),"spread":cap*10000//v},"features")
    known={}
    for t,path in enumerate(paths):
        alpha=(1,len(h))[t]
        base=prod(length+alpha for length in h)
        marks=[]
        for steps in path:
            full=prod(length+alpha*r for length,r in zip(h,steps,strict=True))
            marks.append(divmod(v*U*(full-base),base*max(1,cap-v))[0])
        check(row["targets"][t]==dict(positions=marks,radices=[list(r) for r in path]),"menu")
        # Every pairwise difference of squared distances is affine.
        # The order at the two endpoints certifies it throughout.
        left=0
        previous=None
        for right,a,b in row["ranges"][t]:
            check(type(right) is int and left<=right<=65536 and (a,b)!=previous,"range")
            for tick in (left,right):
                ordered=sorted(range(len(path)),key=lambda k:((2*tick-marks[k])**2,k))
                first,second=[known.setdefault(path[k],len(known)) for k in ordered[:2]]
                check((a,b)==(first,second),"different nearest pair")
            previous=a,b
            left=right+1
        check(left==65537,"truncated tick line")
    check(row["programs"]==[list(r) for r in known],"test names")
    return list(known)


def verify_fees(cal,values,plans,levels,capacity):
    shape=len(plans[0])
    density,limit,steps,dyadic=values[:4]
    arg=tuple(values[4:4+shape])
    require=values[4+shape:-1]
    check(limit==capacity and len(require)==len(levels) and min(require)>0,"count output")
    cost=dict(zip(levels,require,strict=True))
    check(density==cost[(1,)*shape],"unblocked size")
    check((dyadic,arg)==(cal["dyadic"],tuple(cal["power"])),"dyadic certificate")
    optimum=min((v,r) for r,v in cost.items() if v*prod(r)<=limit)
    check(optimum==(cal["path"],tuple(cal["witness"])),"path choice")
    best=min(dyadic,optimum[0])
    fees=[cost[r] for r in plans]
    passed=[v<=limit//prod(r) and v<=9*best//8 for r,v in zip(plans,fees,strict=True)]
    check(fees==cal["entries"] and best==cal["best"] and
          all(type(f) is bool and f!=s for f,s in zip(cal["failed"],passed,strict=True)),"prices or labels")
    check(cal["counts"]==values[-1] and cal["counts"]>=len(levels),"calibration calls")
    return Counter(tasks=1,offers=len(fees),eligible=sum(passed),unreachable=int(not any(passed)),
                   checks=len(levels),grid_nodes=steps,path_win=int(optimum[0]<dyadic),
                   reached_win=int(any(x and v<dyadic for x,v in zip(passed,fees,strict=True))))


def verify(folder,oracle,seed):
    manifest=parse(folder/"manifest.json")
    check(set(manifest)=={"seed","times","rows"} and manifest["seed"]==seed,"origin")
    expected=list(specifications(seed))
    entries=[]
    lines=[str(len(expected))]
    registry=[]
    docs={}
    costs=Counter()
    for k,(key,kind,n,w,extra) in enumerate(expected):
        if k%8==0:
            doc=parse(folder/(key+".json"))
            check(set(doc)=={"key","seed","rows","table"},"group schema")
            check(doc["key"]==key and doc["seed"]==seed and len(doc["rows"])==len(doc["table"])==8,"group")
            tm=parse(folder/(key+"-time.json"))
            check(set(tm)=={"setup","calibration","digest"},"time schema")
            check(token(tm)==manifest["times"][key] and tm["digest"]==token(doc),"time binding")
            for part in ("setup","calibration"):
                cpu,wall=tm[part]
                check(type(cpu) is type(wall) is int and cpu>=0 and wall>0,"time")
                costs[part]+=cpu
            docs[key]=doc
            registry.append([key,token(doc)])
        row,cal=doc["rows"][k%8],doc["table"][k%8]
        schema(row,cal)
        check((kind,n,w,extra)==(row["kind"],row["n"],row["weights"],row["extra"]),"shape")
        spans,axis=menus(kind,n,w,row["capacity"])
        plans=verify_chart(row,spans,axis)
        levels=sorted(set(spans[0]+spans[1]))
        lines.append(" ".join(map(str,[kind,n,len(w),extra,len(levels),*w])))
        lines.extend(" ".join(map(str,r)) for r in levels)
        entries.append((row,cal,plans,levels))
    check(registry==manifest["rows"] and set(manifest["times"])==set(docs),"manifest")
    raw=run([str(oracle.resolve())],input=("\n".join(lines)+"\n").encode(),stdout=-1,check=True).stdout
    stats={}
    for spec,line in zip(entries,raw.splitlines(),strict=True):
        row,cal,plans,levels=spec
        values=list(map(int,line.split()))
        check(row["size"]==values[0],"region size")
        stats.setdefault(row["kind"],Counter()).update(verify_fees(cal,values,plans,levels,row["capacity"]))
    return dict(seed=seed,registry=registry,proof=sha256(raw).hexdigest(),stats=stats,cpu_ns=costs),docs


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for key in ("folder","oracle","out"):
        p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--seed",default=FIXTURE)
    args=p.parse_args()
    audit,_=verify(args.folder,args.oracle,args.seed)
    write(args.out,audit)
    print(audit["stats"])
