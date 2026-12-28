"""Audit each offer, stopping certificate, budget snapshot and observed bit.

Use the independent histogram solver on actual and hypothetical rejection
sets. Validate the full policy even when only one of its rows changes.
"""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from io import StringIO
from math import isfinite
from pathlib import Path
from subprocess import run
import json
import runpy

here=Path(__file__).resolve().parent
records=runpy.run_path(str(here/"tile_catalog.py"))
check,parse,token,write=(records[k] for k in ("check","parse","token","write"))
inputs=runpy.run_path(str(here/"committee_inputs.py"))
FIXTURE=records["FIXTURE"]
BUDGETS=(0,8,16,32,64)


def read(path):
    return json.loads(Path(path).read_bytes())


def index(v):
    return v[1]//1000,v[3]//500,v[9],v[10],v[13]//2000


def validate_registry(registry,seed):
    def law(w):
        return [[0,k,c] for k,c in enumerate(w) if c]
    ref=read("results/experiment-order/controls.json")
    expected={"hash":[],"direct":law(read("model/trial-order.json")),
              "predicted":law(ref["history"]["weights"]),"impact":"impact","hybrid":"hybrid",
              "forced":[[0,18,1],[0,25,1]],"first-both":[[0,9,1]],
              "support":[[0,16,1]],"near":[[0,17,1]],"uncertainty":[[0,21,1]]}
    prior={}
    if seed!=FIXTURE:
        def terms(label):
            p=Path("results/committee")
            result=read(p/(label+"-check.json"))
            training=(p/(label+".json")).read_bytes()
            original="c8d834932d23a650c159f19d8f47f66d70b40758f02479db594d104b57b3da64"
            stream=original
            if label=="mixed":
                stream="93d5285c5c69c837c9ae14f8cf7dba98ba704f653001a4fdfabf0e45ce991831"
                check(result["original"]==original and json.loads(training)["curriculum"]["original"]
                      ==original,"mixed source")
            check(result["source"]==sha256(training).hexdigest() and result["mode"]==label and
                  result["observations"]==stream==json.loads(training)["observations"],"learning receipt")
            rules=[t["terms"] for t in result["stages"]]
            check(len(rules)==7 and rules==[t["weights"] for t in json.loads(training)["stages"]],"terms")
            return rules
        t=terms("growing")
        check(terms("fresh")==[t[0]]*7 and t[0]==expected["support"],"single family controls")
        check(t[-1]==read("model/committee.json"),"export")
        for i in range(2,7):
            expected["update-"+str(i)]=t[i-1]
        expected.update(learned=t[6],linear=terms("linear")[-1],permuted=terms("permuted")[-1],
                        mixed=terms("mixed")[-1],memory="memory")
        expected["remove-products"]=[a for a in t[6] if a[0]==0]
        counts=defaultdict(lambda:[1,1])
        for _,_,_,rows,ys,_ in inputs["data"]():
            for row,target in zip(rows,ys,strict=True):
                for vec,bit in zip(inputs["q"]["compute"](row),target,strict=True):
                    counts[index(vec)][int(bit)]+=1
        prior={k:10000*v[1]//sum(v) for k,v in counts.items()}
    check(token(registry["models"])==token(expected),"unauthorized policy")
    check(token(registry["memory"])==token([list(k)+[prior[k]] for k in sorted(prior)]),"lookup")
    return expected,prior


class Batch:
    def __init__(self,doc):
        self.doc=doc
        seed=doc["seed"]
        key=doc["key"]
        if seed==FIXTURE:
            family,j=key.split("-")
            salt="test/"+("1" if family=="line" else "2")+"/"+str(int(j))
        else:
            salt=seed+"/tile/"+key
        labels=[z["failed"] for z in doc["table"]]
        self.ids=[(i,j) for i,row in enumerate(labels) for j in range(len(row))]
        self.x,self.programs,self.partitions,self.bad=inputs["make"](doc["rows"],labels,salt)
        raw=StringIO()
        print(8,len(self.ids),len(self.programs),len(self.partitions),file=raw)
        for row in self.x+self.programs:
            print(*row,file=raw)
        for side in self.partitions:
            print(side,file=raw)
        self.wire=raw.getvalue()
        self.checksum=sha256(self.wire.encode()).hexdigest()
        self.answers={}

    def policy(self,p):
        cut,left,right=p
        check(-1<=cut<len(self.partitions) and 0<=left<len(self.programs) and
              0<=right<len(self.programs) and (cut!=-1 or left==right),"invalid split")
        mask=self.partitions[cut] if cut!=-1 else 255
        return [self.programs[left if mask>>i&1 else right][i*2:i*2+2] for i in range(8)]

    def bill(self,p):
        loss=first=solved=better=0
        for i,(a,b) in enumerate(self.policy(p)):
            first+=1-self.bad[a]
            loss+=self.bad[a]*(1+self.bad[b])
            chosen=b if self.bad[a] else a
            if not self.bad[chosen]:
                solved+=1
                entry=self.doc["table"][i]
                better+=int(entry["entries"][self.ids[chosen][1]]<entry["dyadic"])
        return [loss,first,solved,better]

    def gather(self,logs):
        needed={frozenset(i for i,v in enumerate(self.bad) if v)}
        for name,report in logs.items():
            check(set(report)=={"states","path","probes"} and type(report["probes"]) is int and
                  report["probes"]>=0 and type(report["path"]) is list and type(report["states"]) is list
                  and all(type(row) is list and len(row)==5 and all(type(x) is int for x in row)
                          for row in report["states"]),"state schema")
            path=report["path"]
            check(all(type(j) is int and 0<=j<len(self.ids) for j in path) and
                  len(path)==len(set(path)),"invalid purchases")
            states=report["states"]
            check([s[0] for s in states]==[0]+[j+1 for j,q in enumerate(path) if self.bad[q]],
                  "changed snapshot positions")
            for k,_,*law in states:
                rejected=frozenset(i for i in path[:k] if self.bad[i])
                needed.add(rejected)
                if name in {"impact","hybrid"}:
                    known=set(path[:k])
                    for a,b in self.policy(law):
                        x=b if a in rejected else a
                        if x not in known:
                            needed.add(rejected|{x})
        return sorted(needed,key=lambda t:(len(t),sorted(t)))

    def replay(self,logs,executable):
        needed=self.gather(logs)
        script=StringIO()
        script.write("1\nprobe 0 0\n"+self.wire)
        print(*self.bad,file=script)
        print(len(needed),file=script)
        for bad in needed:
            print(0,len(bad),*sorted(bad),file=script)
        answer=run([executable,"states"],input=script.getvalue().encode(),stdout=-1,check=True)
        for key,line in zip(needed,answer.stdout.splitlines(),strict=True):
            floor,c,l,r,total,near,n,*details=map(int,line.split())
            check(total>0 and near>=0 and len(details)==27*n,"state answer")
            offers={details[j]:details[j+1:j+27] for j in range(0,len(details),27)}
            policy=[c,l,r]
            expected=set()
            for a,b in self.policy(policy):
                if a not in key:expected.add(a)
                elif b not in key:expected.add(b)
            check(len(offers)==n and set(offers)==expected,"wrong pending set")
            self.answers[key]=(floor,policy,offers)

    def score(self,name,rule,memory,log):
        path=log["path"]
        charged=[]
        states=[]
        rejected=frozenset()
        probes=0
        while True:
            value,p,options=self.answers[rejected]
            states.append([len(charged),value,*p])
            rank={}
            for u,v in options.items():
                if u in charged:
                    continue
                if rule in ("impact","hybrid"):
                    height,other,_=self.answers[rejected|{u}]
                    moved=sum(before!=after for before,after in zip(self.policy(p),self.policy(other)))
                    check((height-value)*10000==v[18]+v[25],"counterfactual")
                    key=[value-height,-moved,v[13]]
                    if rule=="hybrid":
                        key[1:1]=[-v[16],-v[17]]
                    probes+=1
                elif rule=="memory":
                    key=[-memory.get(index(v),5000)]
                else:
                    key=[-sum((v[i]*v[j]//10000)*w for i,j,w in rule)]
                rank[u]=[*key,self.x[u][0]]
            # Charge one test at a time. Disclosing a success cannot
            # change the still-pending tests' scores in this state.
            while rank:
                q=min(rank,key=rank.get)
                del rank[q]
                check(len(charged)<len(path) and q==path[len(charged)],"different purchase "+name)
                charged.append(q)
                if self.bad[q]:
                    rejected=rejected|{q}
                    break
            else:
                break
        optimum,guide,_=self.answers[frozenset(i for i,z in enumerate(self.bad) if z)]
        check((value,p)==(optimum,guide) and value==self.bill(p)[0],"false certificate")
        check(states==log["states"] and charged==path and probes==log["probes"],"logged work")
        snapshots=[]
        for b in BUDGETS:
            latest=next(z for z in reversed(states) if z[0]<=b)
            snapshots.append(self.bill(latest[2:]))
        return dict(price=len(path),rejected=len(rejected),probes=probes,
                    final=self.bill(p),curve=snapshots,solution=p)


def verify(folder,records_folder,stamp,executable):
    receipt=parse(stamp)
    seed=receipt["seed"]
    groups=receipt["registry"]
    registry=parse(folder/"registry.json")
    check(set(registry)=={"seed","groups","models","memory","schedules"},"registry fields")
    check((registry["seed"],registry["groups"])==(seed,groups),"catalog")
    models,memory=validate_registry(registry,seed)
    setup=parse(folder/"setup.json")
    def interval(row):
        return type(row) is list and len(row)==2 and all(type(x) is int and x>=0 for x in row)
    check(setup["digest"]==token(registry) and set(setup)=={"digest","encoded","lookup"}
          and interval(setup["encoded"]) and interval(setup["lookup"]),"bad setup")
    traces={}
    times={}
    checks={}
    for name in models:
        doc=parse(folder/(name+".json"))
        bill=parse(folder/(name+"-time.json"))
        check(set(doc)=={"registry","name","groups"} and
              set(bill)=={"digest","actor","child_seconds","parent_ns"} and interval(bill["parent_ns"]),
              "receipt schema")
        check(doc["registry"]==token(registry) and doc["name"]==name,"foreign result")
        check(bill["digest"]==token(doc),"timer linkage")
        check(set(doc["groups"])==set(bill["actor"])==set(k for k,_ in groups),"omitted episode")
        check(all(interval(row) and row[1]>0 for row in bill["actor"].values())
              and len({d for n,d in bill["actor"].values()})==1
              and type(bill["child_seconds"]) in (float,int) and isfinite(bill["child_seconds"]) and bill["child_seconds"]>=0,"clock")
        times[name]=token(bill)
        checks[name]=token(doc)
        traces[name]=doc["groups"]
    output={}
    counts=0
    for (key,digest),ticket in zip(groups,registry["schedules"],strict=True):
        data=parse(records_folder/(key+".json"))
        check(token(data)==digest,"wrong episode")
        job=Batch(data)
        check(job.checksum==ticket,"wire representation")
        group={k:r[key] for k,r in traces.items()}
        job.replay(group,executable)
        counts+=len(job.answers)
        output[key]={name:job.score(name,rule,memory,group[name]) for name,rule in models.items()}
        print("verified",key,flush=True)
    return dict(seed=seed,catalog=token(receipt),registry=token(registry),states=counts,
                traces=checks,measurements=times,setup=token(setup),groups=output,budgets=list(BUDGETS))


if __name__=="__main__":
    a=ArgumentParser(description=__doc__)
    for s in ("folder","records-folder","stamp","executable","out"):
        a.add_argument("--"+s,type=Path,required=True)
    args=vars(a.parse_args())
    out=args.pop("out")
    verified=verify(**args)
    write(out,verified)
    print(verified["states"],"distinct batch states")
