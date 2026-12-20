"""Standard-library replay of all 285,120 integer predictions.

Propagate 24 machines simultaneously by bit-slicing. Separately compute
matching values by minimum vertex cover DP on the restricted forest.
"""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import gzip
import json
import sys

# State lanes are indexed by (four unary functions per associative operation).
OPS=((0,0,0),(0,0,1),(0,1,0),(0,1,1),(1,0,1),(1,1,1))
TABLES=tuple((a,b) for a in (0,1) for b in (0,1))
EMPTY=(0,1,0,0,1,0)
F=[sum(1<<i for i in range(24) if OPS[i//4][j]) for j in range(3)]
G=[sum(1<<i for i in range(24) if TABLES[i%4][j]) for j in range(2)]
ZERO=sum(1<<i for i in range(24) if EMPTY[i//4])
LANES=[sum(((z>>i)&1)<<(16*i) for i in range(8)) for z in range(256)]


def check(ok,message):
    if not ok:
        raise ValueError(message)


def replay(parent,disabled):
    n=len(parent)
    check(n<65536 and len(disabled)==len(set(disabled)),"field width or repeated restriction")
    off=set(disabled)
    check(all(0<u<n and parent[u]>=0 for u in off),"invalid restriction")
    yes,no=[1]*n,[0]*n
    accum=[-1]*n
    cover=packed=0
    for v in reversed(range(n)):
        z=accum[v]
        if z<0:
            z=ZERO
        state=(G[0]&~z)|(G[1]&z)
        packed+=LANES[state&255]+(LANES[(state>>8)&255]<<128)+(LANES[state>>16]<<256)
        u=parent[v]
        if u==-1 or v in off:
            cover+=min(yes[v],no[v])
        else:
            no[u]+=yes[v]
            yes[u]+=min(yes[v],no[v])
            prev=accum[u]
            accum[u]=state if prev<0 else (
                (F[0]&~(prev|state)) | (F[1]&(prev^state)) | (F[2]&prev&state))
    response=[]
    for i in range(24):
        ones=(packed>>(16*i))&65535
        response.extend((0,ones,n-ones,n))
    return cover,response


def verify(folder):
    expected=json.loads((folder/"accuracy.json").read_bytes())
    check(expected["seed"]=="8648bb4804098517771f9643c18083a27ce68a1f","seed")
    b=gzip.decompress((folder/"predictions.json.gz").read_bytes())
    check(sha256(b).hexdigest()==expected["sha256"],"content digest")
    cases=json.loads(b)
    check(len(cases)==432,"orientation count")
    samples=0
    groups=defaultdict(lambda:[[0,0,0,0] for _ in range(96)])
    orientations=defaultdict(list)
    for entry in cases:
        tag=entry["tag"]
        family,size,seed=tag.split("-")
        p=entry["parent"]
        n=len(p)
        check(int(size)==n and seed in ("0","1","2") and p[0]==-1 and
              all(type(p[v]) is int and 0<=p[v]<v for v in range(1,n)),"parent array")
        check([len(x["cuts"]) for x in entry["rows"]]==
              sorted({0,1,2,8,min(n-1,32),n//2,n-1}),"missing query size")
        heads=[]
        for row in entry["rows"]:
            value,guesses=replay(p,row["cuts"])
            check(value==row["answer"] and guesses==row["predictions"],"independent answer")
            heads.append(value)
            samples+=1
            for j,y in enumerate(guesses):
                d=abs(y-value)
                for z in (groups[family][j],groups["all"][j]):
                    z[0]+=1
                    z[1]+=int(d==0)
                    z[2]+=d
                    z[3]=max(z[3],d)
        check(entry["orientation"]==len(orientations[tag]),"orientation index")
        orientations[tag].append(tuple(heads))
    expected_tags={f"{family}-{n}-{i}" for family in ("path","binary","comb","broom","cayley","recursive")
                   for n in (31,63,127,256,511,1024,2049,4096) for i in range(3)}
    check(set(orientations)==expected_tags and all(len(x)==3 and len(set(x))==1
          for x in orientations.values()),"orientation invariance")
    check(samples==2970,"wrong sample count")
    actual={k:[dict(total=n,exact=e,absolute=s,worst=w) for n,e,s,w in rows] for k,rows in groups.items()}
    check(actual==expected["methods"],"summary statistics")
    perfect=[i for i,row in enumerate(actual["all"]) if row["worst"]==0]
    check(perfect==expected["perfect"]==[25,58] and expected["index"]==58,"perfect settings")
    print(samples,"independent minimum covers,",96*samples,"integer forecasts checked. Perfect:",perfect)


if __name__=="__main__":
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path("results/edit-test"))
