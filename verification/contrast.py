"""Independent contrast audit using expanded links and bit-sliced source machines."""
from collections import Counter,defaultdict
from functools import lru_cache
from itertools import product
from math import comb,isclose,sqrt
from pathlib import Path
import copy
import gzip
import json
import runpy
import sys

HERE=Path(__file__).parent
E=runpy.run_path(str(HERE/"edits.py"))
A=runpy.run_path(str(HERE/"aggregate.py"))
S=A["sel"]
W=(2,6,4,2,2,2,2,6)
MACHINES=list(product(*(range(k) for k in W)))
ENC=list(product(range(2),range(6),range(4)))
OP=[sum(1<<i for i,(_,f,_) in enumerate(ENC) if E["ASSOC"][f][j]) for j in range(3)]
NEG=[sum(1<<i for i,(_,_,g) in enumerate(ENC) if E["unary"](g,j)) for j in range(2)]
ANCHOR=sum(1<<i for i,(a,_,_) in enumerate(ENC) if a)
SPREAD=[sum(((v>>j)&1)<<(8*j) for j in range(8)) for v in range(256)]
read,check=E["read"],E["check"]


def fields(n,links,mask):
    """Explicitly subdivide, then recurse at each interior site, not a jump formula."""
    g=[[] for _ in range(2*n+2)]
    queries=[]
    for i,(a,b) in enumerate(links):
        path=[a]
        for _ in range(4+((mask>>i)&1)):
            path.append(len(g))
            g.append([])
        path.append(b)
        for x,y in zip(path,path[1:]):
            g[x].append(y)
            g[y].append(x)
        queries.extend([path[1],path[-2]])
    @lru_cache(None)
    def send(x,exclude):
        if len(g[x])==1:
            return ANCHOR
        a,*rest=[send(v,x) for v in g[x] if v!=exclude]
        if rest:
            b,=rest
            a=(OP[0]&~(a|b))|(OP[1]&(a^b))|(OP[2]&a&b)
        return (NEG[0]&~a)|(NEG[1]&a)
    def pack(x):
        return sum(SPREAD[(x>>j)&255]<<(8*j) for j in range(0,48,8))
    one=two=0
    for x in queries:
        a,b=(send(u,x) for u in g[x])
        one+=pack(a^b)
        two+=pack(a&b)
    send.cache_clear()
    out=[]
    for z in range(48):
        a,b=(one>>(8*z))&255,(two>>(8*z))&255
        out.append((len(queries)-a-b,a,b,2*(n+2)))
    return out


@lru_cache(None)
def outputs(t):
    values=[]
    for readout in product((0,1),repeat=4):
        n=sum(t)
        k=sum(i*j for i,j in zip(t,readout))
        for f in range(6):
            values.append(E["reduce_truth"](f,n,k))
    return tuple(values)


def census(records,keys):
    groups=defaultdict(list)
    for i,k in enumerate(keys):
        groups[k].append(i)
    return tuple(tuple(x) for x in groups.values() if len(x)>=2)


def calculate(rows,groups):
    scores=[0]*4608
    for group in groups:
        n=len(group)
        for z in range(48):
            counts=Counter(rows[j][z] for j in group)
            if len(counts)<2:
                continue
            hist=[(outputs(k),v) for k,v in counts.items()]
            for j in range(96):
                q=sum(freq for bits,freq in hist if bits[j])
                scores[96*z+j]+=q*(n-q)
    return sum(comb(len(g),2) for g in groups),scores


def digest(scores):
    def tr(minimum):
        return [list(p) for p in sorted({c[1:3] for c,x in zip(MACHINES,scores) if x>=minimum})]
    return dict(any=tr(1),best=tr(max(scores)),highest=max(scores),
                histogram={str(i):k for i,k in Counter(scores).items()})


def scan(first,second,teachers):
    raw=read(first/"dispersion.json")
    actual=read(second/"scores.json")
    seeds=list(map(str,E["SEEDS"]))
    totals=defaultdict(lambda:[0]*4608)
    pairs=Counter()
    earliest=None
    for j,(n,form) in enumerate(((1,"chain"),(2,"chain"),(3,"chain"),(4,"chain"),
                                 (4,"fork"),(5,"chain"),(5,"fork"))):
        edges=A["topology"](n,form)
        rows=[fields(n,edges,i) for i in range(1<<len(edges))]
        base=[i.bit_count() for i in range(len(rows))]
        roles=[(w,(i%(1<<(n-1))).bit_count()) for i,w in enumerate(base)]
        cache={}
        same=[]
        for seed,record in zip(seeds,teachers,strict=True):
            c0,c=[tuple(r["code"]) for r in record["versions"]]
            def collect(code):
                z=ENC.index(code[:3])
                return [(w,row[z]) for w,row in zip(base,rows)]
            last=collect(c)
            bit=MACHINES.index(c)%96
            condition=[(w,outputs(table)[bit]) for w,table in last]
            keys={"repeat":base,"hidden":last,"initial":collect(c0),"roles":roles,"answer":condition}
            partition={}
            for k,v in keys.items():
                sig=census(rows,v)
                partition[k]=sig
                if sig not in cache:
                    cache[sig]=calculate(rows,sig)
                amount,scores=cache[sig]
                pairs[seed,k]+=amount
                totals[seed,k]=[a+b for a,b in zip(totals[seed,k],scores)]
                if k=="repeat" and seed=="101":
                    check(dict(n=n,shape=form,pairs=amount,**digest(scores))==raw["rows"][j],"original scan")
                    if earliest is None and max(scores)>0:
                        for ids in sorted(sig,key=lambda x:base[x[0]]):
                            for x in ids[1:]:
                                a=ids[0]
                                hits=[k for k in range(48) if outputs(rows[a][k])!=outputs(rows[x][k])]
                                if hits:
                                    cnt=sum(sum(u!=v for u,v in zip(outputs(rows[a][k]),outputs(rows[x][k])))
                                            for k in hits)
                                    earliest=dict(n=n,shape=form,weight=base[a],masks=[a,x],distinguish=cnt,
                                         transitions=[list(t) for t in sorted({ENC[k][1:] for k in hits})])
                                    break
                            if earliest:
                                break
                if k=="hidden" and seed=="101":
                    result=dict(pairs=amount,**digest(scores))
            same.append(partition["roles"]==partition["hidden"])
        check(actual["panels"][j]==dict(n=n,shape=form,same=same,hidden=result),"conditional score")
        if n<4 or form=="fork":
            check(raw["prefixes"][str(n)]==dict(pairs=pairs["101","repeat"],
                  **digest(totals["101","repeat"])),"size prefix")
        print(n,form,len(rows),"subdivisions independently scored",flush=True)
    check(earliest==raw["first"] and pairs["101","repeat"]==raw["pairs"]==753260 and
          totals["101","repeat"]==raw["scores"],"first contrast")
    for (seed,k),scores in totals.items():
        check(actual["by_seed"][seed][k]==dict(scores=scores,pairs=pairs[seed,k],**digest(scores)),
              "score array")
    return totals


def compare_source(results,first,second):
    rules=set(results.values())
    errors={c:Counter() for c in rules}
    ctr=Counter()
    def one(g,top,rings,expected,mode,step):
        for c in rules:
            predictions=S["run"](g,top,c[:-1],rings)
            for i in range(0,len(top),step):
                group=predictions[i:i+step]
                y=E["reduce_truth"](c[-1],len(group),sum(group))
                errors[c][mode]+=int(y!=max(expected[i:i+step]))
        ctr[mode]+=(len(top)+step-1)//step
    raw=read_gzip(Path("results/selector-matrices.json.gz"))
    for filename in sorted(Path("results/selector-test").glob("*-*.json")):
        for panel in read(filename):
            for i,item in enumerate(panel["instances"]):
                name=filename.stem+f'-{panel["index"]}-{i}'
                g=A["queries"]["from_rows"](raw[name],item["matrix_sha256"])
                _,rings=S["links"](g)
                top=item["proposals"]
                one(g,top,rings,[int(item["forced"][v]<item["best"]) for v in top],"matrix",len(top))
    for row in read("results/selector-test/trees.json")["cases"]:
        for mode,size in [("tree",len(row["proposals"])),("single",1),("four",4)]:
            one(list(map(set,row["adj"])),row["proposals"],{},row["blocked"],mode,size)
    for result in (read(first/"test.json")["reuse"],read(second/"reuse.json")):
        check(dict(ctr)==result["denominators"],"source denominators")
        for name,counts in result["errors"].items():
            check(dict(errors[results[name]])==counts,"source answer replay")
    print("Original task recomputed",dict(ctr),flush=True)


def read_gzip(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def check_updates(training,data):
    """Independent gradient replay with a separate guard for null directions.

    If every allowed assignment of all other fields admits every value of
    one field, its log mass is independent of that entire categorical row.
    Adam can amplify roundoff there. Check its change from initialization
    separately. Require the original tolerance for all identifiable weights.
    """
    allowed=[c for c,on in zip(MACHINES,data) if on]
    free=[len({c[:j]+c[j+1:] for c in allowed})*n==len(allowed) for j,n in enumerate(W)]
    start,end=training["versions"]
    for checkpoint,j in ((start,0),(end,96)):
        check(checkpoint["steps"]==j and tuple(map(len,checkpoint["logits"]))==W,"checkpoint shape")
        check([x.index(max(x)) for x in checkpoint["logits"]]==checkpoint["code"],"decoding")
    w=[r.copy() for r in start["logits"]]
    m=[[0.]*n for n in W]
    v=[[0.]*n for n in W]
    history,=training["history"]
    check(len(history["loss"])==96 and history["remaining"]==len(allowed) and
          history["match"]==(tuple(end["code"]) in allowed) and history["answer"]==1,"fit metadata")
    largest=[0.]*4
    for step,reference in enumerate(history["loss"],1):
        loss,g=S["loss_gradient"](w,allowed)
        largest[0]=max(largest[0],abs(reference-loss))
        check(abs(reference-loss)<1e-10,"negative log-mass disagreement")
        for j,row in enumerate(g):
            for i,x in enumerate(row):
                if free[j]:
                    check(abs(x)<1e-13,"nonzero free gradient")
                m[j][i]=.9*m[j][i]+.1*x
                v[j][i]=.999*v[j][i]+.001*x*x
                w[j][i]-=.12*m[j][i]/(1-.9**step)/(sqrt(v[j][i]/(1-.999**step))+1.e-8)
    check(abs(S["loss_gradient"](w,allowed)[0]-history["after"])<1e-10,"final objective")
    check([r.index(max(r)) for r in w]==end["code"],"optimizer changed a decision")
    for j,row in enumerate(w):
        for i,x in enumerate(row):
            y=end["logits"][j][i]
            if free[j]:
                initial=start["logits"][j][i]
                check(max(abs(x-initial),abs(y-initial))<2e-7,"motion in a flat coordinate")
                largest[1]=max(largest[1],abs(x-y))
                largest[3]+=int(not isclose(x,y,rel_tol=1e-7,abs_tol=1e-8))
            else:
                check(abs(x-y)<1e-8,"trained weight mismatch")
                largest[2]=max(largest[2],abs(x-y))
    return largest


def audit(first,second):
    teachers=read(first/"learn.json")
    totals=scan(first,second,teachers)
    fitted=read(second/"learn.json")
    charges=read(second/"charges.json")
    labelled=read(first/"test.json")
    transitions=read("results/edits/decisions.json")["given"]
    results={}
    success=Counter()
    numerical=[]
    for i,seed in enumerate(E["SEEDS"]):
        s=str(seed)
        for name in ("first","hidden","answer","initial","roles","repeat","runner","continue"):
            training=teachers[i] if name=="first" else fitted[s][name]
            field={"first":"repeat","runner":"repeat","continue":"hidden"}.get(name,name)
            scores=totals[s,field]
            threshold=sorted(set(scores))[-2 if name=="runner" else -1]
            data=[int(x==threshold) for x in scores]
            adjusted=copy.deepcopy(training)
            if name=="continue":
                check(adjusted["versions"][0]==teachers[i]["versions"][-1],"warm initialization")
                for rec in adjusted["versions"]:
                    rec["steps"]-=96
            else:
                check(adjusted["versions"][0]==teachers[i]["versions"][0],"seed mismatch")
            numerical.append(check_updates(adjusted,data))
            final=training["versions"][-1]
            code=tuple(final["code"])
            record=labelled["fits"][i] if name=="first" else charges[s][name]
            run=record["target" if name=="first" else "run"]
            trial=transitions["".join(map(str,code[1:3]))]
            check(record["trial"]==trial and run["versions"][0]["logits"][:2]==final["logits"][1:3],
                  "source to target")
            exact=E["fitting"](run,seed,trial["path"],code[1:3])
            check(record["exact"]==(len(exact)==2 and bool(exact[-1])),"target verdict")
            success[name]+=int(record["exact"])
            results[s if name=="first" else name+"-"+s]=code
    print("40 source and target trajectories replayed",dict(success),flush=True)
    a,b,c,d=zip(*numerical)
    print("Maximum errors in loss, flat and learned logits",max(a),max(b),max(c),
          "flat coordinates past the original tolerance",int(sum(d)),flush=True)
    compare_source(results,first,second)


if __name__=="__main__":
    home=Path(sys.argv[1]) if len(sys.argv)>1 else Path("results")
    audit(home/"contrast",home/"second")
