"""Recheck every compact missing-value certificate by direct signal sorting."""
from hashlib import sha256
from pathlib import Path
from statistics import median
import argparse
import json
import math
import runpy

lib=runpy.run_path(str(Path(__file__).with_name("missing.py")))
check=lib["check"]


def load(p):
    return json.loads(p.read_bytes())


def save(p,data):
    raw=(json.dumps(data,separators=(",",":"),sort_keys=True,allow_nan=False)+"\n").encode()
    if p.exists():
        check(p.read_bytes()==raw,"archived report differs")
    else:
        with p.open("xb") as handle:
            handle.write(raw)


def timing(path,seed,records):
    stats={}
    for r in range(4,14):
        n=4+(1<<r)
        item=load(path/f"width-{n}.json")
        check(item["width"]==n and item["seed"]==seed,"timing identity")
        methods=("sort","rank") if n<=1028 else ("rank",)
        order=[(actor,j) for j in range(3) for actor in sorted(methods,key=lambda label:
            sha256(f"{seed}/{n}/{j}/{label}".encode()).digest())]
        rows=item["times"]
        check(order==[(r["method"],r["repeat"]) for r in rows],"timing order")
        for row in rows:
            check(all(math.isfinite(row[m]) and row[m]>0 for m in ("cpu","elapsed")),"clock")
            if row["method"]=="rank":
                check(row["work"]==records[n]["work"],"different work")
        stats[n]={label:{m:median(row[m] for row in rows if row["method"]==label)
                      for m in ("cpu","elapsed")} for label in methods}
    return stats


def critical():
    # Display-only approximation. The separate constants checker bounds
    # the crossing by rational inequalities, with no floating-point input.
    def mass(t):
        a,b=0.,1.
        for _ in range(60):
            r=(a+b)/2
            if math.erf((r+t/2)/math.sqrt(2))+math.erf((r-t/2)/math.sqrt(2))<1:
                a=r
            else:
                b=r
        high,low=b-t/2,b+t/2
        return low*math.exp(-high*high/2)+high*math.exp(-low*low/2)
    a,b=.19,.21
    goal=1.01*mass(0.)
    check(mass(a)<goal<mass(b),"crossing")
    for _ in range(55):
        t=(a+b)/2
        if mass(t)<goal:
            a=t
        else:
            b=t
    return round((a+b)/2,10)


def predict(x,bits,t):
    a=4*t*(2**bits)/(x**2.5)
    cut=max(1.,min(2.,a**.4))
    return round((cut-1.)+2*a/3*(cut**(-1.5)-2**(-1.5)),9)


def report(src,out,seed,clocks,fixture):
    manifest=load(src/"inputs.json")
    check(manifest["seed"]==seed and len(seed)==40,"freeze")
    required={"algofoundry/missing.py","verification/missing.py","verification/missing_constants.py",
              "docs/missing-law.md","docs/missing-algorithm.md","bench/missing_panel.py"}
    check(manifest["files"]=={f:sha256(Path(f).read_bytes()).hexdigest() for f in required},
          "frozen inputs")
    expected=(set(range(4,2052))|{(1<<j)+4 for j in range(14)}|
             {3*(1<<j)+4 for j in range(13)}) if not fixture else {4,5,6}
    check(manifest["widths"]==sorted(expected),"width list")
    records={}
    costs=[]
    for path in sorted(src.glob("range-*.json")):
        group=load(path)
        check(group and int(path.stem.split("-")[1])==min(map(int,group)),"range label")
        if clocks:
            measured=load(clocks/path.name)
            check(measured.keys()==group.keys(),"grid receipt")
            costs.extend(measured.values())
        for key,row in group.items():
            n=int(key)
            check(n in expected and n not in records and row["certificate"]["width"]==n,"width")
            records[n]=row
    check(set(records)==expected,"omitted or missing widths")
    answers={}
    for i,n in enumerate(sorted(records)):
        row=records[n]
        data=lib["certificate"](row["certificate"])
        # Avoid serializing exponentially long binomial coefficients.
        data["excess_ppb"]=round(data.pop("excess")*10**9)
        check(0<=data["excess_ppb"]<=10000000,"one percent bound")
        answers[n]=data
        if i%128==0 or n>2051:
            print(n,data,flush=True)
    result=dict(seed=seed,widths=answers)
    if not fixture:
        result["sequences"]={}
        for base in (1,3):
            cases=[]
            for r in range(14 if base==1 else 13):
                n=base*(1<<r)+4
                prediction=2*r-1 if base==1 else (5*r+1)//2+4
                cases.append(dict(r=r,n=n,observed=answers[n]["bits"],predicted=prediction))
            result["sequences"][base]=cases
            print("sequence",base,[(c["r"],c["observed"],c["predicted"]) for c in cases],flush=True)
        # Distribution by fixed-width bands in h=N-4.
        result["bands"]={}
        result["cumulative"]={}
        t=critical()
        result["critical_approx"]=t
        for j in range(4,11):
            x=1<<j
            samples=[answers[n]["bits"] for n in range(x+4,2*x+4)]
            result["bands"][x]={q:samples.count(q) for q in sorted(set(samples))}
            result["cumulative"][x]=[
                dict(bits=b,normalized=round((2**b)/x**2.5,10),
                     fraction=sum(a<=b for a in samples)/x,limit=predict(x,b,t),
                     low=predict(x,b,.19),high=predict(x,b,.21))
                for b in range(max(0,min(samples)-1),max(samples)+2)]
        if clocks:
            check(load(clocks/"inputs.json")==manifest,"measurement inputs")
            result["timing"]=timing(clocks,seed,records)
            result["costs"]={m:sum(t[m] for t in costs) for m in ("cpu","elapsed")}
            print("CPU",result["costs"],flush=True)
    save(out,result)
    print(len(records),"compact precision results verified",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--src",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--seed",required=True)
    p.add_argument("--clocks",type=Path)
    p.add_argument("--fixture",action="store_true")
    report(**vars(p.parse_args()))
