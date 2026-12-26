"""Independent reconstruction of wave and periodic measurement equations."""
from argparse import ArgumentParser
from fractions import Fraction as F
from hashlib import sha256,shake_256
from pathlib import Path
import json
import runpy

basic=runpy.run_path(str(Path(__file__).with_name("round_proof.py")))
check=basic["check"]


def dot(a,b):
    return sum(v*w for v,w in zip(a,b,strict=True))


def keys(tiny):
    for name in ("wave","fringe"):
        for scale in range(4):
            for s in ([(3,6,7,9)[scale]] if tiny else range(6,10)):
                for repeat in range(1 if tiny else 4):
                    for tag in ("uniform","unequal","shift"):
                        yield "-".join(map(str,(name,scale,s,repeat,tag)))


def regenerate(seed,key):
    family,level,size,rep,tag=key.split("-")
    wave=family=="wave"
    s=int(size)
    width=(10,12,14,16)[int(level)] if wave else (19,23,29,31)[int(level)]
    length=width*(2 if wave else 1)
    topic=key.rsplit("-",1)[0]
    random=shake_256((seed+"/signed/"+topic).encode()).digest(110)
    first=range(width) if wave else range(1,(width+1)//2)
    ranks=sorted((sha256((seed+"/"+topic+"/channel/"+str(i)).encode()).hexdigest(),i) for i in first)
    ordinary=tag=="uniform"
    tight=tag=="shift"
    channels=[]
    noise=[20 if ordinary else 11+random[24+i]%21 for i in range(length)]
    for j,(_,k) in enumerate(ranks[:s]):
        t=1+random[j]%3 if wave else random[j]%width
        channels.append([k,t])
        if wave:
            precision=(4 if ordinary else random[96+j]%6+2)<<(2*t)
        else:
            precision=18 if ordinary else 9+random[96+j]%19
        noise.append(precision)
    target=[0]*length
    sign=1-2*(random[s+1]&1)
    for j in range(width):
        index=(j+random[s])%width
        if wave:
            a=sign*(1 if 2*j<width else -int(tight))
            target[index]=-a
            target[width+index]=a
        else:
            target[index]=sign*(1-2*((j&1) if tight else int(j>=width//2)))
    return dict(family=family,height=length//width,width=width,target=target,
                channels=channels,noise=noise,tolerance=("1/500" if tight else "1/100"))


def readout(spec,v):
    n=spec["width"]
    if spec["family"]=="wave":
        # Evolve unscaled rational displacements from two initial times.
        states={-1:v[:n],0:v[n:]}
        for j in range(max(b for a,b in spec["channels"])):
            z=states[j]
            states[j+1]=[2*z[i]-states[j-1][i]+F(z[(i+1)%n]+z[i-1]-2*z[i],4)
                         for i in range(n)]
        calibrated=[states[t][i]*4**t for i,t in spec["channels"]]
        check(all(x.denominator==1 for x in calibrated),"uncalibrated wave")
        return list(v)+list(map(int,calibrated))
    check(spec["family"]=="fringe" and n%2==1,"frequency law")
    def tri(r):
        x=F(r,n)
        return round(3-12*abs(x-round(x)))
    return list(v)+[sum(z*tri(i*q+phi) for i,z in enumerate(v)) for q,phi in spec["channels"]]


def system(spec):
    b=list(spec["target"])
    p=len(b)
    s=len(spec["channels"])
    M=[readout(spec,[int(j==r) for r in range(p)]) for j in range(p)]
    cols=[[-row[p+k] for row in M]+[int(j==k) for j in range(s)] for k in range(s)]
    return M,b,b+[0]*s,cols


def verify(proof):
    spec=proof["spec"]
    test,wanted,offset,cols=system(spec)
    obs=spec["noise"]
    n=len(obs)
    real=F(proof["real"])
    x=list(map(F,proof["row"]))
    q=list(map(F,proof["dual"]))
    check(len(x)==len(q)==n and [dot(x,r) for r in test]==wanted,"real constraints")
    check(all(dot(q,r)==0 for r in cols) and all(abs(a)<=b for a,b in zip(q,obs)) and
          dot(q,offset)==dot(map(abs,x),obs)==real>0,"dual invalid")
    zero=proof["inactive"]
    check(len(zero)==len(cols) and sorted(set(zero))==zero and all(type(i) is int and 0<=i<n and
          not x[i] for i in zero),"basis labels")
    basic["determinant"]([[r[k] for k in zero] for r in cols])
    d=proof["bits"]
    check(type(d) is int and 0<=d<=80,"precision")
    gain=1<<d
    z=proof["x"]
    check(len(z)==n and all(type(t) is int for t in z) and
          [dot(z,r) for r in test]==[v*gain for v in wanted],"integer constraints")
    total=dot(map(abs,z),obs)
    budget=gain*real*(1+F(spec["tolerance"]))
    check(total<=budget,"cost bound")
    sample=[((r+3)*(r+17)+7)%43-21 for r in range(len(wanted))]
    signal=readout(spec,sample)
    for polarity in (-1,1):
        actual=[a+polarity*(b if v>=0 else -b) for a,b,v in zip(signal,obs,z)]
        check(dot(z,actual)-gain*dot(wanted,sample)==polarity*total,"adversarial error")
    if d>0:
        return basic["check_tree"](proof["tree"],[w*(gain//2) for w in offset],
                                   cols,set(range(len(cols))),obs,budget/2)
    check(proof["tree"] is None,"unneeded lower bound")
    return 0


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--fixture",required=True,type=Path)
    args=p.parse_args()
    tally=0
    for k,s in zip(keys(True),json.loads(args.fixture.read_bytes()),strict=True):
        doc=s["proof"]
        check(k==s["key"] and doc["spec"]==regenerate("signed-fixture",k),"fixture specification")
        tally+=verify(doc)
    print("Verified all signed fixture proofs",tally)
