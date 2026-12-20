"""Check all individual and simultaneous mesh edits and every timed query.

The random inputs come from the frozen generator. No matching, tree indexing,
native application or learned code is imported by this standard-library check.
"""
from collections import Counter,defaultdict
from hashlib import sha256
from itertools import combinations
from pathlib import Path
from statistics import median
import csv
import gzip
import json
import runpy
import sys

R=Path("results")
INPUTS=runpy.run_path("algofoundry/edit_inputs.py")
ORIGINAL="8648bb4804098517771f9643c18083a27ce68a1f"
BINARY="e173b47967e83979462b1283d25550f80ac7d0ef"
EXTENDED="0d51c85f8d5ed340ffdb748df4a2de3d09dad634"


def check(q,why):
    if not q:
        raise ValueError(why)


def get(path):
    return json.loads(path.read_bytes())


def cover(p,removed):
    # Two costs per vertex for covering edges of each component.
    n=len(p)
    take,skip=[1]*n,[0]*n
    off=set(removed)
    total=0
    for u in range(n-1,-1,-1):
        v=p[u]
        best=take[u] if take[u]<skip[u] else skip[u]
        if v<0 or u in off:
            total+=best
        else:
            take[v]+=best
            skip[v]+=take[u]
    return total


def initialize():
    model=get(Path("model/edits.json"))
    c=[row.index(max(row)) for row in model["logits"]]
    check(c==model["code"]==[3,2,1,0],"model revision")
    return sha256(b"0 1 1 1 0 1 0\n")


def append(d,values):
    d.update((" ".join(map(str,values))+"\n").encode())


def example(i,source):
    data=get(R/"edit-examples"/(str(i)+".json"))
    check(data["geometry"]["triangles"]==source["faces"] and data["geometry"]["vertices"]==source["vertices"],
          "changed geometry")
    for case in data["outputs"]:
        g=source["adjacency"]
        check(g==case["adjacency"],"changed operator")
        edges={(u,v) for u,row in enumerate(g) for v in row if u<v}
        disabled=set(map(tuple,case["forbidden"]))
        matched=set(map(tuple,case["matching"]))
        paid=set(case["cover"])
        check(disabled<=edges and matched<=edges-disabled,"ineligible edge")
        check(len({u for edge in matched for u in edge})==2*len(matched)==2*len(paid),"conflicting reuses")
        check(all(u in paid or v in paid for u,v in edges-disabled),"uncertified optimum")
        expected=2*len(edges)-len(paid)
        ops=case["program"]["ops"]
        check(expected==case["minimum"]==len(ops),"wrong circuit length")
        refs=[{u} for u in range(len(g))]
        sources=[set() for _ in g]
        for v,(x,y,*shift) in enumerate(ops):
            check(shift==[0]*3 and 0<=x<len(refs) and 0<=y<len(refs) and refs[x].isdisjoint(refs[y]),
                  "invalid addition")
            refs.append(refs[x]|refs[y])
            sources.append(sources[x]|sources[y]|{v})
        uses=Counter()
        for v,(out,dx,dy,dz) in enumerate(case["program"]["out"]):
            check(dx==dy==dz==0 and refs[out]==set(g[v])|{v},"incorrect output")
            uses.update(sources[out])
        shared={tuple(sorted(refs[z+len(g)])) for z,f in uses.items() if f>1}
        check(shared==matched,"undeclared reuse")


def mesh():
    data=get(R/"edit-bench/mesh-edits.json")
    total=Counter()
    hist=Counter()
    signs={}
    dig=initialize()
    for tag in ("110m-short","110m-long","50m-short","50m-long"):
        items=json.loads(gzip.decompress((R/"mesh"/(tag+".json.gz")).read_bytes()))
        for case in items:
            g=case["adjacency"]
            # Independently assign a breadth-first ID from each face.
            pos={0:0}
            seq=[0]
            p=[-1]
            for v in seq:
                for u in g[v]:
                    if u not in pos:
                        pos[u]=len(seq)
                        p.append(pos[v])
                        seq.append(u)
            key=tag+"-"+str(case["id"])
            n=len(p)
            check(n==len(g),"tree coverage")
            append(dig,[key,n,*p])
            word=data["answers"][key]
            base=cover(p,[])
            check(len(word)==n*(n-1)//2 and base==case["direct"]-case["minimum"],"single count")
            total["graphs"]+=1
            singles=[0]+[base-cover(p,[u]) for u in range(1,n)]
            check(singles[1:]==list(map(int,word[:n-1])),"one cut")
            total["single"]+=n-1
            for j,(u,v) in enumerate(combinations(range(1,n),2),n-1):
                d=base-cover(p,(u,v))
                check(d==int(word[j]),"joint count")
                total["both"]+=1
                a,b=sorted([singles[u],singles[v]])
                hist[f"{a}{b}{d}"]+=1
                r=d-a-b
                if r and (r not in signs or n<signs[r]["n"]):
                    labels=[sorted([seq[i],seq[p[i]]]) for i in (u,v)]
                    signs[r]=dict(tag=key,n=n,cuts=[u,v],physical=labels,
                                  before=case["minimum"],after=case["minimum"]+d)
            if tag=="110m-short" and case["id"] in (14,21):
                example(case["id"],case)
        print(tag,total,"checked",flush=True)
    check(data["histogram"]==dict(hist) and data["totals"]==dict(total) and
          data["examples"]=={str(i):v for i,v in signs.items()} and dig.hexdigest()==data["digest"],
          "mesh tables")
    print("Confirmed",dict(hist),flush=True)


def extra(binary=False):
    families=("path","binary","cayley","recursive") if binary else INPUTS["FAMILIES"]
    for family in families+("series","mixed"):
        gen=INPUTS["generator"](BINARY if binary else EXTENDED,("binary/" if binary else "dispatch/")+family)
        if family in INPUTS["FAMILIES"]:
            n=65536
            edges=INPUTS["tree"](family,n,gen)
        else:
            n=65535
            m=21845
            edges=[(i,i+1) for i in range(m-1)]
            for v in range(m):
                chain=family=="series" or gen.randrange(2)==1
                edges.extend(((v,v+m),(v+int(chain)*m,v+2*m)))
        p,_=INPUTS["orient"](edges,0)
        counts=(2,8,32,128) if binary else (1,2,8,32,n//4)
        yield family,p,[(k,[gen.sample(range(1,n),k) for _ in range(8 if k>128 else 64)])
                        for k in counts]


def timing(extended,binary=False):
    folder=R/("binary-time" if binary else "dispatch" if extended else "edit-bench")
    data=get(folder/"times.json")
    check(data["seed"]==(BINARY if binary else EXTENDED if extended else ORIGINAL),"benchmark seed")
    answers={}
    routes={}
    table=defaultdict(dict)
    with (folder/("binary.csv" if binary else "dispatch.csv" if extended else "edits.csv")).open() as io:
        for row in csv.DictReader(io):
            key=(row["tag"],int(row["k"]))
            count=int(row["cases"])
            if row["stage"]=="answers":
                check(key not in answers,"duplicate labels")
                answers[key]=list(map(int,row["payload"].split()))
                check(len(answers[key])==count,"answer count")
                continue
            if row["stage"]=="routes":
                check(extended and key not in routes,"unexpected trace")
                trace=Counter()
                for entry in row["payload"].split():
                    q,visits=map(int,entry.split("/"))
                    kind=("empty","single","scan","early","restart")[q]
                    n,k=int(row["n"]),key[1]
                    expected=("single",) if k==1 else (("scan",) if 8*k*k.bit_length()>=n else ("early","restart"))
                    check(kind in expected and 0<=visits<=4*k and (kind!="restart" or visits==4*k),"route bound")
                    trace[kind]+=1
                check(sum(trace.values())==count,"route count")
                routes[key]=dict(trace)
                continue
            check(row["stage"]==("build" if key[1]==0 else "query"),"timing stage")
            group=table[key+(row["method"],)]
            j=int(row["round"])
            check(j not in group,"duplicate timing")
            t=count*int(row["repeats"])
            group[j]=(int(row["cpu_ns"])/t,int(row["elapsed_ns"])/t,int(row["payload"]))
    dig=initialize()
    quantity=0
    replay={}
    for tag,p,batches in (extra(binary) if extended or binary else INPUTS["benchmark"](ORIGINAL)):
        append(dig,[tag,len(p),*p])
        append(dig,[len(batches)])
        out=dict(build={},query={})
        if extended:
            out["routes"]={}
        replay[tag]=out
        for k,requests in [(0,[])]+batches:
            if k:
                append(dig,[k,len(requests)])
                row=out["query"][str(k)]={}
                if extended:
                    out["routes"][str(k)]=routes.pop((tag,k))
                gold=answers.pop((tag,k))
                for cuts,answer in zip(requests,gold,strict=True):
                    append(dig,cuts)
                    check(cover(p,cuts)==answer,"independent minimum cover of timed input")
                    quantity+=1
            else:
                row=out["build"]
            methods=["scan","incremental","index"]+(["lookup"] if k<=1 else [])
            if extended:
                methods+=["unary","hybrid"]
            if binary:
                methods=["specialized","generic","incremental","unary"]+(["ordered"] if k else [])
            for method in methods:
                rounds=table.pop((tag,k,method))
                check(sorted(rounds)==list(range(11 if k else 9)),"round count")
                cpu,wall,size=zip(*rounds.values())
                check(min(cpu)>=0 and min(wall)>0 and len(set(size))==1,"invalid timing or payload")
                row[method]=dict(cpu=median(cpu),wall=median(wall),bytes=size[0])
        print(tag,"verified",flush=True)
    check(not answers and not table and not routes and dig.hexdigest()==data["digest"],"coverage")
    check(replay==data["summary"],"timing summary")
    print(quantity,"timed answers verified with minimum covers",flush=True)


if __name__=="__main__":
    mode=sys.argv[1] if len(sys.argv)>1 else "all"
    if mode not in ("all","mesh","original","dispatch","binary"):
        raise SystemExit("choose mesh, original, dispatch, binary or all")
    if mode in ("mesh","all"):
        mesh()
    if mode in ("original","all"):
        timing(False)
    if mode in ("dispatch","all"):
        timing(True)

    if mode in ("binary","all"):
        timing(False,True)
