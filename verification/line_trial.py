"""Rebuild digit and acoustic costs, check every interval decision and score.

The scores are verified by computing *both* endpoints of every folded
measurement after opening the saved forecast log. This is a verification
procedure, independent of the production screen and control implementations.
"""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from fractions import Fraction as F
from hashlib import sha256,shake_256
from itertools import combinations
from math import comb
from pathlib import Path
from statistics import median
import runpy

checks=runpy.run_path(str(Path(__file__).with_name("blend.py")))
reader=checks["reader"]
read,check,raw,dot=(checks[k] for k in ("read","check","raw","dot"))


def image_line(pixels):
    move=[]
    for j,x in enumerate(pixels):
        a,b=divmod(j,8)
        ix=[max(0,a-1),a,min(7,a+1)]
        iy=[max(0,b-1),b,min(7,b+1)]
        move.append(median([pixels[i*8+k] for i in ix for k in iy])-x)
    edges=[(i,i-1) for i in range(64) if i%8]+[(i,i-8) for i in range(8,64)]
    def value(u):
        state=[a*100+b*u for a,b in zip(pixels,move,strict=True)]
        return sum(abs(a*100-t) for a,t in zip(pixels,state,strict=True))+sum(
                   abs(state[i]-state[j]) for i,j in edges)
    return value


def trend(levels):
    # Least squares slope per rank interval of two units.
    n=len(levels)
    center=round(F(sum(levels),n))
    numerator=sum((i*2+1-n)*a for i,a in enumerate(levels))
    # Sum of squared centered ranks is n(n^2 - 1)/3.
    grad=round(F(3*numerator,n*(n*n-1))) if n>1 else 0
    def value(u):
        return sum(abs(100*(v-center)-u*grad*(2*j+1-n)) for j,v in enumerate(levels))
    return value


def data(tiny):
    if tiny:
        images=[list(range(8))*8,[0]*64,[16 if j%7==0 else 0 for j in range(64)]]
        for i,row in enumerate(images):
            yield f"check-{i}",image_line(row)
        for j,list_y in enumerate(([10],[0,0,0],[1,5,9,2],[8,10,4,15,13]),3):
            yield f"check-{j}",trend(list_y)
        return
    folder=Path("examples/line")
    digits=(folder/"digits.csv").read_bytes()
    air=(folder/"airfoil.tsv").read_bytes()
    check(sha256(digits).hexdigest()=="6ebb3d2fee246a4e99363262ddf8a00a3c41bee6014c373ed9d9216ba7f651b8"
          and sha256(air).hexdigest()=="10ee06e6cfb27dae6b44213d421d217012fb1f9b697592e73a4e4016b52d425f",
          "raw data identity")
    for j,line in enumerate(digits.splitlines()):
        yield f"digits-{j:04}",image_line([int(i) for i in line.split(b",")[:64]])
    spectra=defaultdict(list)
    for line in air.decode().splitlines():
        v=list(map(F,line.split()))
        spectra[tuple(v[1:5])].append((v[0],v[-1]))
    for i,setup in enumerate(sorted(spectra)):
        row=sorted(spectra[setup],key=lambda t:t[0])
        yield f"air-{i:03}",trend([int(1000*t[1]) for t in row])


def synthetic(control,menu):
    values=[]
    targets=[]
    limits=[]
    for j in range(2160):
        code=shake_256(("line-teacher-"+str(j)).encode()).digest(25)
        pairs=[((256*code[2*i+1]+code[2*i+2])%401-200,1+code[i+17]%4)
               for i in range(code[0]%8+1)]
        def curve(t):
            return sum(abs(z+t)*w for z,w in pairs)
        values.append(tuple(F(curve(u)+curve(v),2) for u,v in reader["sensors"]))
        targets.append(curve(100))
        limits.append(curve(0)-1)
    tables=checks["score_tables"](values,dict(prices=targets,thresholds=limits),menu)
    return checks["sparse"](tables,2,control)


def models(folder,menu):
    ctrl=read(folder/"control.json")
    synthetic(ctrl,menu)
    result={"synthetic":ctrl["model"]["coefficients"],"envelope":menu,
      "secants":[(0,0,1,-2,0,0,0,0,0,0,0,0,1),(0,1,0,2,0,-4,2,0,0,0,0,0,-1)]}
    for j in range(1,6):
        combo=read(Path(f"results/blend/stage-{j}.json"))["model"]
        rows=[]
        for s,w in zip((1,-1),combo["weights"],strict=True):
            components=[a for a in menu if a[-1]*s>0]
            check(len(w)==len(components) and min(w)>=0 and max(w)>0,"combination weights")
            rows.append(checks["integers"]([sum(F(q*c,abs(a[-1])) for a,q,c in
                     zip(components,w,col,strict=True)) for col in zip(*components,strict=True)]))
        checks["verify_model"](combo,rows)
        result[f"blend-{j}"]=rows
        for k in range(1,4):
            spec=read(Path(f"results/screen/fits/stage-{j}-k{k}.json"))["model"]
            rows=list(map(tuple,spec["coefficients"]))
            check(all(a in menu for a in rows) and len(rows)==2*k,"invalid screen")
            result[f"k{k}-{j}"]=rows
    return result


def vote(rows,point):
    for j,rule in enumerate(rows,1):
        if dot(rule[:-1],point[:-1])+rule[-1]*(point[-1]-200*int(rule[-1]>0))<0:
            return [rule[-1]<0,j]
    return [None,len(rows)]


def pair(base,other):
    plus=len(other-base)
    minus=len(base-other)
    size=plus+minus
    p=F(sum(comb(size,k) for k in range(minus+1)),2**size)
    return dict(wins=plus,losses=minus,p=str(p),saved=plus-minus,
                positive=plus>minus and 20*p<1)


def verify(folder,fixture=False):
    program=read(Path("results/screen/program.json"))
    reader["analysis"]["check_program"](program)
    menu=sorted(tuple(r["coefficients"]) for r in program["relations"] if r["coefficients"][-1])
    bank=models(folder,menu)
    votes=read(folder/"votes.json")
    truth=read(folder/"endpoints.json")
    missed={}
    masks={}
    stats={}
    labels=Counter()
    improvements=Counter()
    tied=Counter()
    visits=0
    count=0
    for case,Ft in data(fixture):
        for factor,tag in [(1,"unit"),(2,"double")]:
            index=case+"-"+tag
            group=case.split("-")[0]+"-"+tag
            if group not in missed:
                missed[group]={name:set() for name in bank}
                masks[group]={row:0 for row in menu}
                stats[group]={name:Counter(one=0,other=0,tests=0) for name in bank}
            count+=1
            ix=labels[group]
            labels[group]+=1
            y={t:Ft(t*factor) for t in program["sites"]}
            a,b=y[0]//100,y[100]//100
            improvements[group]+=b<a
            tied[group]+=b==a
            check([a,b]==truth[index],"changed objective")
            check(set(votes[index])==set(bank),"changing competitors")
            point=[y[l]+y[r] for l,r in reader["sensors"]]+[2*y[0]]
            for row in menu:
                if vote([row],point)[0] is not None:
                    masks[group][row]|=1<<ix
            for name,rows in bank.items():
                actual=vote(rows,point)
                check(actual==votes[index][name],"wrong forecast")
                choice,n=actual
                stats[group][name]["tests"]+=n
                if choice is None:
                    missed[group][name].add(index)
                else:
                    check(choice==(b<a),"false certification")
                    stats[group][name]["one" if choice else "other"]+=1
                visits+=1
    check(count==len(truth)==len(votes)==(14 if fixture else 3806),"case count")
    if not fixture:
        report=read(folder/"summary.json")
        check(set(report["groups"])==set(missed),"extra or missing subgroup")
        for key,all_rows in missed.items():
            result=report["groups"][key]
            check(result["count"]==labels[key] and result["improved"]==improvements[key]
                  and result["tied"]==tied[key],"case total")
            check(set(result["arms"])==set(all_rows) and set(result["pairs"])==set(all_rows)-{"k2-5"}
                  and len(result["portfolios"])==3,"missing comparisons")
            for policy,cases in all_rows.items():
                s=stats[key][policy]
                check(result["arms"][policy]==dict(queries=len(cases),tests=s["tests"],
                  inferred_better=s["one"],inferred_other=s["other"]),"agent totals")
                if policy!="k2-5":
                    expected=pair(all_rows["k2-5"],cases)
                    expected["ties"]=labels[key]-expected["wins"]-expected["losses"]
                    check(result["pairs"][policy]==expected,"unmatched score")
            for k,table in enumerate(result["portfolios"],1):
                # Lower and upper covers are disjoint on all real records.
                freq=[]
                for sign in (1,-1):
                    pool=[v for r,v in masks[key].items() if r[-1]*sign>0]
                    bins=Counter()
                    for pack in combinations(pool,k):
                        q=0
                        for x in pack:
                            q|=x
                        bins[q.bit_count()]+=1
                    freq.append(bins)
                rates=Counter()
                for i,t in freq[0].items():
                    for j,h in freq[1].items():
                        rates[labels[key]-i-j]+=t*h
                check(table==dict(candidates=sum(rates.values()),best=min(rates),worst=max(rates),
                      mean=str(F(sum(i*n for i,n in rates.items()),sum(rates.values()))),
                      histogram=[list(v) for v in sorted(rates.items())]),"portfolio distribution")
        def agreed(target,others):
            return all(pair(items["k2-5"],items[other])["positive"]
                       for name,items in missed.items() if name.endswith(target) for other in others)
        controls=("secants","synthetic")
        check(report["decision"]==dict(experience=agreed("-unit",controls),
            cumulative=agreed("-unit",controls+("k2-1","k2-3")),shift=agreed("-double",controls)),
              "unsupported compound decision")
    return dict(problems=count,comparisons=visits,wrong=0,policies=len(bank),groups=labels)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--out",type=Path)
    p.add_argument("--fixture",action="store_true")
    args=p.parse_args()
    result=verify(args.input,args.fixture)
    print(result)
    if args.out:
        with args.out.open("xb") as f:
            f.write(raw(result))
