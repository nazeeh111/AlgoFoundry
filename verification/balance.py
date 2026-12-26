"""Independent geometry, Hamming counts and traffic certificate.

The fixed-order oracle and recorded verdict strings are verified by
read_transfer.py. Reuse only those archived observations and the
independent compiler. No import of the learner or experiments.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from itertools import product
from math import comb
from pathlib import Path
import runpy

reader=runpy.run_path(str(Path(__file__).with_name("read_transfer.py")))
read,check,raw,FORM=(reader[k] for k in ("read","check","raw","FORMS"))
Q=10**7
CUT=9841811
PROFILES=((1,11),(3,11),(5,13),(7,11),(13,16),(63,11),(65,11))
PANEL=(1,3,5,7,13,31,61,63,65,67,95,127,191,255,511,1023,4095)


def program(data):
    signs={}
    for r in FORM:
        cols=tuple(i for i,u in enumerate(r[:-1]) if u)
        check(len(cols)>=2,"unexpected early proof")
        if len(cols)==2:
            check(signs.setdefault(cols,r[-1]<0)==(r[-1]<0),"opposite signs on one pair")
    check(len(signs)==10 and [k for k,s in signs.items() if s]==[(2,11)],"short proofs")
    check(data["pairs"]==[[list(i),v] for i,v in sorted(signs.items())],"incorrect supports")
    w=read(Path("model/read-order.json"))
    check(w["cut"]==CUT and w["prefix"]==[2] and w["test"]==2 and w["low"][0]==11
          and w["high"][:2]==[3,6],"wrong program")
    # Recheck the three inequalities used in the proof as homogeneous integer forms.
    for v in ({2:-1,11:2,12:-1},{2:1,3:-2,12:1},{2:-1,3:2,6:2,12:-1}):
        check(tuple(v.get(i,0) for i in range(13)) in FORM,"missing inequality")


def traffic(data):
    tasks={}
    totals={"heat":Counter(),"aperture":Counter()}
    for f in Path("results/read-transfer").glob("*-*-*.json"):
        response=read(f)
        oracle=response["actors"]["oracle"]["total"]
        votes=Counter(response["verdict"])
        s,l,u=[votes[c] for c in "10?"]
        n=s+l+u
        bill=sum(k*v for k,v in response["actors"]["stage-5"]["hist"])
        # Try both choices of privileged verdict symbol.
        lower=min(3*s+2*l,3*l+2*s)+12*u
        check(lower<=oracle and 256%n==0 and response["paths"]==n,"invalid lower bound")
        row=dict(pass_count=s,fail_count=l,direct=u,paid=bill,lower=lower,saved=lower-bill,oracle=oracle)
        group=totals[f.stem.split("-")[0]]
        for k,v in row.items():
            group[k]+=v
            group["scaled_"+k]+=v*256//n
        group["exact"]+=int(lower==oracle)
        group["positive"]+=int(bill<lower)
        group["negative"]+=int(bill>lower)
        tasks[f.stem]=row
    check(len(tasks)==432 and data["tasks"]==tasks and data["totals"]==totals,"billing disagreement")
    return {k:dict(exact=row["exact"],raw=row["saved"],scaled=row["scaled_saved"],
            optimum=row["scaled_oracle"]-row["scaled_paid"]) for k,row in totals.items()}


def geometry(path,d):
    """Condition the actual covariance successively, tracking exchangeable
    diagonals, off-diagonals and the single remaining replica separately."""
    h=len(path)
    m=2**d
    r=64*m+2*h+1
    mu=(h+2)*r
    B=F(h*(m-1),2)
    check(r%2==1 and h*(m-1)>B,"previous precision is feasible")
    def moments(c):
        left,right=B/(1-c),B/(1+c)
        shift=(left+right)/(h+2)
        return shift,(left*left+right*right)/(h+2)-shift*shift
    u,v=moments(m)
    a,b=moments(m//2)
    between=-u*a
    off=-u*u
    for i,bit in enumerate(path):
        check(0<v<b and -F(1,2)<u<0,"pivot or first option")
        innovation=-int(bit)-u
        a+=innovation*between/v
        u+=innovation*off/v
        b-=between**2/v
        between-=between*off/v
        v,off=v-off**2/v,off-off**2/v
    check(-F(1,2)<a<0 and b>0,"terminal nearest rule")
    z=[r-int(x) for x in path]
    def curve(k):
        value=2*r+a*(1-F(k,100))
        row=[abs(m*(r-q))+abs(q) for q in z]
        return (sum(row)+abs(m*r-m*value/2)+abs(value)-mu)/B
    readings=[]
    sites=[(t,t) for t in (0,-50,50,75)]
    sites.extend((-t,t) for t in (25,75,100,125,150,200))
    sites.extend([(25-66,25+66),(75-66,75+66)])
    for i,(j,k) in enumerate(sites):
        readings.append((curve(j)+curve(k))/2-(curve(0) if 4<=i<10 else 0))
    check(curve(100)*B==(m-1)*path.count("1"),"price")
    return mu,B,readings


def instrument(row):
    h,d=row["h"],row["bits"]
    choices=([*map("".join,product("01",repeat=h))] if h<=7 else
             ["1"*k+"0"*(h-k) for k in (h//2,h//2+1,0,h)])
    check(choices==[r["path"] for r in row["cases"]],"unexpected paths")
    for item in row["cases"]:
        seq=item["path"]
        mu,B,values=geometry(seq,d)
        check(row["budget"]==str(B) and row["optimum"]==mu,"real optimum")
        k=seq.count("1")
        # Every observed scalar happened to agree with nearest tick to
        # within half a tick. Exact ties may round either way.
        distance=max(abs(v*Q-round(v*Q)) for v in values)
        check(F(item["max_error"])==distance and abs(values[2]*Q-item["first"])<=distance,
              "observed tick discrepancy")
        check(item["cost"]==mu+k*(2**d-1) and item["reads"]==2+int(
            2*k<h and item["first"]>CUT),"calibration cost")


def hamming(r):
    h=r["h"]
    # Substitute c=1024 in the intercept and coefficient of k.
    m=2048
    s=m*m+1
    den=((h+2)*s-2*h)*(m//2+1)
    # x2 = 2k/h + [s - 2k(m+1)/h]/den.
    # At a half tick the even cutoff would be accepted. CUT is odd.
    def high(k):
        return (2*k*den+s*h-2*k*(m+1))*2*Q>=(2*CUT+1)*h*den
    j=h//2
    k0=next((k for k in range(j+1) if high(k)),None)
    count=0 if k0 is None else sum(comb(h,k) for k in range(k0,j+1))
    check((count>0)==(h>=65) and r==dict(h=h,bits=11,adaptive_min=2**(h+1),
          fixed_min=5*2**(h-1),charged=2**(h+1)+count,first_weight=k0,three_reads=count),
          "incorrect binomial tally")


def verify(data):
    program(data)
    totals=traffic(data)
    check(tuple((v["h"],v["bits"]) for v in data["instruments"])==PROFILES
          and tuple(t["h"] for t in data["grouped"])==PANEL,"case list")
    for row in data["instruments"]:
        instrument(row)
        print("physical",row["h"],flush=True)
    for item in data["grouped"]:
        hamming(item)
    return dict(traffic=totals,physical=sum(len(t["cases"]) for t in data["instruments"]),
                grouped=len(PANEL),largest=PANEL[-1],first_failure=65)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--data",type=Path,default=Path("results/balance.json"))
    p.add_argument("--out",type=Path,required=True)
    opts=p.parse_args()
    result=verify(read(opts.data))
    print(result,flush=True)
    with opts.out.open("xb") as f:
        f.write(raw(result))
