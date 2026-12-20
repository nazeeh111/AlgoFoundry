"""Independent charge fit audit. Use a clean standard-library interpreter."""
from collections import Counter
from functools import lru_cache
from itertools import product
from pathlib import Path
from math import exp,log,sqrt
import json
import sys

DIMS=(6,4,2,2)
CODES=list(product(*(range(n) for n in DIMS)))
SEEDS=[101,211,307,401,503]
ASSOC=((0,0,0),(0,0,1),(0,1,0),(0,1,1),(1,0,1),(1,1,1))
GOOD={25,58}
POOLS=("chain","paths","branch","given","incorrect")


def check(flag,what):
    if not flag:
        raise ValueError(what)


def read(p):
    return json.loads(Path(p).read_bytes())


def reduce_truth(f,k,r):
    if k==0:
        return int(f in (1,4))
    if k==1:
        return r
    return (0,int(r==k),r%2,int(r>0),1-(k-r)%2,1)[f]


def unary(f,x):
    return (f>>(1-x))&1


def fold_model(code,forest):
    f,u,a,b=code
    def node(t):
        result=[node(child) for child in t]
        v=unary(u,reduce_truth(f,len(t),sum(x for x,_ in result)))
        return v,(a,b)[v]+sum(y for _,y in result)
    return node(forest)[1]


def all_trees():
    # Grow every recursive tree by appending a last leaf. Canonicalize only
    # when recording a shape, independently of the training shape generator.
    trees={}
    for n in range(1,10):
        for p in product(*(range(j) for j in range(1,n))):
            rep=[""]*n
            children=[[] for _ in range(n)]
            for i in reversed(range(n)):
                rep[i]="("+"".join(sorted(children[i]))+")"
                if i:
                    children[p[i-1]].append(rep[i])
            if rep[0] in trees:
                continue
            g=[[] for _ in range(n)]
            for i,u in enumerate(p,1):
                g[u].append(i)
            def convert(u):
                return tuple(convert(v) for v in g[u])
            t=convert(0)
            # The known optimum here is a minimum cover by subset enumeration.
            edges=[(1<<u)|(1<<(v+1)) for v,u in enumerate(p)]
            best=min(y.bit_count() for y in range(1<<n) if all(y&e for e in edges))
            path=all(len(q)+int(i!=0)<=2 for i,q in enumerate(g))
            trees[rep[0]]=best,path,[fold_model(c,t) for c in CODES]
    return dict(sorted(trees.items(),key=lambda x:(len(x[0]),x[0])))


def compatible(code,trans):
    return trans is None or code[:2]==trans


def decode(rows):
    check(tuple(map(len,rows))==DIMS,"logit dimensions")
    return tuple(x.index(max(x)) for x in rows)


def close(a,b):
    return abs(a-b)<2e-7


def moments(w,indices):
    # Explicit categorical probability over the permitted program indices.
    design=[(i,CODES[i]) for i in indices]
    mass=[exp(w[f]+w[6+u]+w[10+a]+w[12+b]) for _,(f,u,a,b) in design]
    total=sum(mass)
    gradient=[0.]*14
    for weight,(_, (f,u,a,b)) in zip(mass,design):
        for j in (f,6+u,10+a,12+b):
            gradient[j]+=weight/total
    return log(total),gradient


def loss(w,start,live):
    a,x=moments(w,start)
    b,y=moments(w,live)
    return a-b,[i-j for i,j in zip(x,y)]


@lru_cache(maxsize=None)
def replay(w0,initial,masks):
    w=list(w0)
    m=[0.]*14
    v=[0.]*14
    steps=0
    out=[]
    for chosen in masks:
        history=[]
        for _ in range(96):
            val,grad=loss(w,initial,chosen)
            history.append(val)
            steps+=1
            for i in range(0 if len(initial)==96 else 10,14):
                g=grad[i]
                m[i]=.9*m[i]+.1*g
                v[i]=.999*v[i]+.001*g*g
                w[i]-=.12*(m[i]/(1-.9**steps))/(sqrt(v[i]/(1-.999**steps))+1e-8)
        out.append((tuple(w),history,loss(w,initial,chosen)[0]))
    return out


def fitting(record,seed,path,trans):
    versions=record["versions"]
    labels=[r for r in path if r["survivors"]]
    check(len(versions)==len(labels)+1==len(record["history"])+1,"history length")
    start=tuple(i for i,c in enumerate(CODES) if compatible(c,trans))
    masks=tuple(tuple(r["survivors"]) for r in labels)
    init=tuple(sum(versions[0]["logits"],[]))
    computed=replay(init,start,masks)
    exact=[]
    for j,version in enumerate(versions):
        code=decode(version["logits"])
        idx=CODES.index(code)
        check(version["steps"]==96*j and version["seed"]==seed and
              version["architecture"]=="AF-edits-1" and tuple(version["code"])==code
              and idx in start,"checkpoint")
        exact.append(int(idx in GOOD))
        if j:
            w,values,last=computed[j-1]
            h=record["history"][j-1]
            check(h["shape"]==labels[j-1]["shape"] and h["consistent"]==(idx in masks[j-1]),
                  "history label")
            check(all(close(x,y) for x,y in zip(w,sum(version["logits"],[]),strict=True)),
                  "Adam update mismatch")
            check(close(last,h["after"]) and all(close(x,y) for x,y in zip(values,h["values"],strict=True)),
                  "objective trace mismatch")
    return exact


def pools(trees,k):
    if k=="chain":
        return [t for t in trees if t=="("*(len(t)//2)+")"*(len(t)//2)]
    if k=="paths":
        return [t for t in trees if trees[t][1]]
    return list(trees) if k=="branch" else ["((()))"]


def decision(record,trees,k):
    transition=record["transition"]
    live=[i for i,c in enumerate(CODES) if not transition or c[:2]==tuple(transition)]
    candidates=pools(trees,k)
    work=0
    j=0
    for _ in range(9):
        if not candidates:
            status="exhausted"
            break
        work+=len(live)*len(candidates)
        def objective(t):
            counts=Counter(trees[t][2][i] for i in live)
            return (sum(v*v for v in counts.values()),len(t),t)
        value,_,t=min(map(objective,candidates))
        if value==len(live)**2 and k not in ("given","incorrect"):
            status="agreement"
            break
        raw=record["path"][j]
        answers=Counter(str(trees[t][2][i]) for i in live)
        check(raw["shape"]==t and raw["index"]==list(trees).index(t) and
              raw["disagreement"]==(len(live)**2-value)//2 and raw["votes"]==answers,"selection")
        target=2 if k=="incorrect" else trees[t][0]
        live=[i for i in live if trees[t][2][i]==target]
        check(raw["answer"]==target and raw["truth"]==trees[t][0] and raw["survivors"]==live,"query answer")
        candidates.remove(t)
        j+=1
        if not live:
            status="inconsistent"
            break
    else:
        status="budget"
    check(work==record["ranking_work"] and status==record["status"] and
          j==len(record["path"]) and live==record["survivors"],"decision record")


def projection(answers):
    for m in (3,5):
        pair=read(f"results/aggregate/pair-{m}.json")
        hist={k:[] for k in ("none","first","second","both","flip")}
        for a,b,f in product(range(2),range(6),range(4)):
            g=[unary(f,q) for q in ASSOC[b]]
            idx=a*32+g[0]*16+g[1]*8+g[2]*4+f
            tables=[z[idx] for z in pair["tallies"]]
            for x in product((0,1),repeat=4):
                counts=[sum(v for q,v in zip(x,r) if q) for r in tables]
                for op in range(6):
                    y,z=[reduce_truth(op,sum(r),num) for r,num in zip(tables,counts)]
                    hist["none"].append((b,f))
                    if y==0:
                        hist["first"].append((b,f))
                    if z==1:
                        hist["second"].append((b,f))
                    if y!=z:
                        hist["both" if y==0 else "flip"].append((b,f))
        for name,rows in hist.items():
            fields=set(rows)
            check(answers[str(m)][name]==dict(consistent=len(rows),
                  transitions=list(map(list,sorted(fields))),useful=len(fields&{(1,2),(3,2)})),
                  "source implications")


def verify(root):
    trees=all_trees()
    check(len(trees)==486,"missing rooted trees")
    certs=read(root/"certificates.json")
    correct=[]
    for i,c in enumerate(CODES):
        r=certs[i]
        check(tuple(r["code"])==c,"certificate code")
        bad=[t for t,(a,_,v) in trees.items() if a!=v[i]]
        if bad:
            check(not r["exact"] and r["counterexample"] in bad and
                  len(bad[0])==len(r["counterexample"]),"nonminimal refutation")
        else:
            check(r["exact"] and r["counterexample"] is None,"incorrect universal code")
            # Check the absorption law for the all-degree proof.
            op,u,zero,one=c
            mark=(zero,one).index(0)
            e=1-mark
            check(all(ASSOC[op][e+v]==v and ASSOC[op][mark+v]==mark and unary(u,v)==1-v
                      for v in range(2)) and reduce_truth(op,0,0)==e,"absorption")
            correct.append(i)
    result=read(root/"report.json")
    check(set(correct)==GOOD and result["correct"]==correct,"universal set")
    projection(result["source"])
    decisions=read(root/"decisions.json")
    total=steps=0
    initial={}
    for pool in POOLS:
        current=decisions[pool]
        for rec in current.values():
            decision(rec,trees,pool)
        if pool!="incorrect":
            opts=result["oracle"][pool]
            choices=pools(trees,pool)
            def alive(t):
                value,_,table=trees[t]
                return {i for i,v in enumerate(table) if v==value}
            target=set.intersection(*map(alive,choices))
            best=min(choices,key=lambda t:(len(alive(t)),len(t),t))
            chosen=opts["minimum_for_attainable"]
            check(chosen and all(t in choices for t in chosen) and
                  set.intersection(*map(alive,chosen))==target and
                  len(chosen)==(1 if len(target)==len(alive(best)) else 2),"teaching length")
            check(opts["oracle_input"]==best and opts["oracle_remaining"]==len(alive(best)) and
                  opts["attainable"]==len(target) and opts["identifies"]==(target==GOOD),"oracle")
        runs=read(root/(pool+".json"))
        check(len(runs)==39 and set(runs)==set(result["pools"][pool]),"method coverage")
        for name,records in runs.items():
            for i,(r,seed) in enumerate(zip(records,SEEDS,strict=True)):
                x=r["versions"][0]
                first=sum(x["logits"][2:],[])
                check(initial.setdefault(seed,first)==first,"different charge initialization")
                if name in ("released","parity"):
                    f=read("model/"+("fold" if name=="released" else "parity-control")+".json")
                elif "-" in name:
                    file,k=name.rsplit("-",1)
                    f=read("results/aggregate/"+file+".json")[i]["versions"][int(k)]
                else:
                    f=None
                if f:
                    check(x["logits"][:2]==f["logits"][1:3],"transition copy")
                trans=decode(x["logits"])[:2] if name!="scratch" else None
                tag="scratch" if trans is None else "".join(map(str,trans))
                if not f:
                    check(tag==name,"control index")
                trial=current[tag]
                exact=fitting(r,seed,trial["path"],trans)
                survivors=set(trial["survivors"])
                item=result["pools"][pool][name][i]
                check(item==dict(prior=tag,exact=exact,consistent=[int(x["consistent"]) for x in r["history"]],
                      guaranteed=bool(survivors) and survivors<=GOOD,status=trial["status"],
                      queries=len(trial["path"])),"fit summary")
                total+=1
                steps+=r["versions"][-1]["steps"]
        print(pool,len(runs)*5,"fits checked",flush=True)
    check(read(root/"selected.json")==read("model/edits.json")==
          read(root/"chain.json")["released"][0]["versions"][-1],"chosen release")
    print(total,"fits,",steps,"steps with repeated traces cached. 486 rooted trees, 94 refutations, 2 exact.")


if __name__=="__main__":
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path("results/edits"))
