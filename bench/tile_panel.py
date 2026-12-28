"""Run one blinded native actor per rule. Only the parent sees target prices."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from io import StringIO
from pathlib import Path
from resource import getrusage,RUSAGE_CHILDREN
from subprocess import PIPE,Popen
import json
from algofoundry.committee import pack
from algofoundry.tiles import require
from algofoundry.trial_priority import descriptors
from .tile_catalog import FIXTURE,token,save,time_now,elapsed


def read(path):
    return json.loads(path.read_bytes())


def scalar(weights):
    return [[0,j,v] for j,v in enumerate(weights) if v]


def controls():
    known=read(Path("results/experiment-order/controls.json"))
    return {"hash":[],"direct":scalar(read(Path("model/trial-order.json"))),
            "predicted":scalar(known["history"]["weights"]),
            "support":[[0,16,1]],"near":[[0,17,1]],"uncertainty":[[0,21,1]],
            "first-both":[[0,9,1]],"forced":[[0,18,1],[0,25,1]],
            "impact":"impact","hybrid":"hybrid"}


def registered_models():
    result=controls()
    root=Path("results/committee")
    def stages(name):
        log=read(root/(name+".json"))
        verified=read(root/(name+"-check.json"))
        require(sha256((root/(name+".json")).read_bytes()).hexdigest()==verified["source"],
                "unverified model log")
        values=[e["weights"] for e in log["stages"]]
        require(values==[e["terms"] for e in verified["stages"]] and len(values)==7,
                "incomplete model")
        return values
    history=stages("growing")
    require(all(v==history[0]==result["support"] for v in stages("fresh")),"source controls changed")
    for k in range(1,6):
        result[f"update-{k+1}"]=history[k]
    result["learned"]=read(Path("model/committee.json"))
    require(result["learned"]==history[-1],"export")
    result["linear"]=stages("linear")[-1]
    result["mixed"]=stages("mixed")[-1]
    result["permuted"]=stages("permuted")[-1]
    result["remove-products"]=[v for v in history[-1] if not v[0]]
    result["memory"]="memory"
    return result


def bucket(x):
    return (x[1]//1000,x[3]//500,x[9],x[10],x[13]//2000)


def frequencies():
    from .committee_data import lessons
    total=Counter()
    miss=Counter()
    for _,_,_,rows,answers,_ in lessons():
        for row,y in zip(rows,answers,strict=True):
            for x,failed in zip(descriptors(row),y,strict=True):
                z=bucket(x)
                total[z]+=1
                miss[z]+=failed
    return {b:(1+miss[b])*10000//(2+count) for b,count in total.items()}


def tie_key(seed,key):
    if seed==FIXTURE:
        tag,i=key.split("-")
        return "test/%d/%d"%({"line":1,"ball":2}[tag],int(i))
    return seed+"/tile/"+key


def compile_group(doc):
    stream=StringIO()
    ordered,fit=pack(stream,doc["rows"],tie_key(doc["seed"],doc["key"]))
    data=stream.getvalue()
    require(len(ordered)==sum(len(z["programs"]) for z in doc["rows"]),"unused ID")
    return data,ordered,len(fit.cuts),len(fit.actions)


def memory_line(rows,items,memory):
    fields=[descriptors(row) for row in rows]
    values=[memory.get(bucket(fields[i][j]),5000) for i,j in items]
    return " ".join(map(str,values))+"\n"


def exchange(worker,fields,labels,extra=""):
    data,items,ncuts,count=fields
    worker.stdin.write(data+extra)
    worker.stdin.flush()
    calls=[]
    programs=[]
    used=set()
    expect_plan=True
    while True:
        line=worker.stdout.readline()
        require(line,"worker stopped")
        mode,*args=line.split()
        numbers=list(map(int,args))
        if mode=="P":
            loss,cut,left,right=numbers
            require(expect_plan and 0<=loss<=2*len(labels) and -1<=cut<ncuts and
                    0<=left<count and 0<=right<count,"policy state")
            programs.append([len(calls),*numbers])
            expect_plan=False
        elif mode=="Q":
            q,=numbers
            require(not expect_plan and q not in used and 0<=q<len(items),"out-of-order request")
            i,j=items[q]
            bit=labels[i][j]
            require(type(bit) is bool,"one-bit evaluator")
            worker.stdin.write("1\n" if bit else "0\n")
            worker.stdin.flush()
            calls.append(q)
            used.add(q)
            expect_plan=bit
        else:
            require(mode=="D" and not expect_plan,"unknown worker response")
            fits,paid,probes,cycles,hz=numbers
            require(fits==len(programs) and paid==len(calls) and probes>=0 and
                    cycles>=0 and hz>0,"unbalanced bill")
            return dict(path=calls,states=programs,probes=probes),[cycles,hz]


def child_cpu():
    tm=getrusage(RUSAGE_CHILDREN)
    return tm.ru_utime+tm.ru_stime


def session(driver,rule,rows,compiled,memory):
    start=time_now()
    original=child_cpu()
    result={}
    times={}
    typ,words=(rule,[]) if isinstance(rule,str) else ("weights",rule)
    # This program receives no filenames or target identifiers. Separate
    # launches keep all previous controllers' answers out of its state.
    with Popen([str(driver.resolve())],stdin=PIPE,stdout=PIPE,text=True,
               env={"LC_ALL":"C"}) as worker:
        try:
            print(typ,len(words),*(v for term in words for v in term),file=worker.stdin)
            print(len(rows),file=worker.stdin)
            for doc,item in zip(rows,compiled,strict=True):
                group=doc["key"]
                facts=[entry["failed"] for entry in doc["table"]]
                extra=memory_line(doc["rows"],item[1],memory) if typ=="memory" else ""
                result[group],times[group]=exchange(worker,item,facts,extra)
            worker.stdin.close()
            require(worker.stdout.read()=="" and worker.wait()==0,"worker exit")
        finally:
            if worker.poll() is None:
                worker.terminate()
    return result,dict(actor=times,child_seconds=child_cpu()-original,parent_ns=elapsed(start))


def run(folder,out,driver,study):
    out.mkdir(parents=True,exist_ok=True)
    if study:
        from tools.tile_lock import registered
        seed=registered()
        models=registered_models()
    else:
        seed=FIXTURE
        models=controls()
    manifest=read(folder/"manifest.json")
    require(manifest["seed"]==seed and len(manifest["rows"])==(64 if study else 8),"origin")
    records=[]
    for key,digest in manifest["rows"]:
        value=read(folder/(key+".json"))
        require(value["key"]==key and value["seed"]==seed and token(value)==digest,"catalog")
        records.append(value)
    start=time_now()
    compiled=[compile_group(z) for z in records]
    encoding=elapsed(start)
    start=time_now()
    memory=frequencies() if study else {}
    lookup=elapsed(start)
    registry=dict(seed=seed,groups=manifest["rows"],models=models,
                  schedules=[sha256(z[0].encode()).hexdigest() for z in compiled],
                  memory=[[*key,b] for key,b in sorted(memory.items())])
    save(out/"registry.json",registry)
    if not (out/"setup.json").exists():
        save(out/"setup.json",dict(encoded=encoding,lookup=lookup,digest=token(registry)))
    for name,rule in models.items():
        path=out/(name+".json")
        receipt=out/(name+"-time.json")
        if not receipt.exists():
            data,hours=session(driver,rule,records,compiled,memory)
            log=dict(groups=data,registry=token(registry),name=name)
            save(path,log)
            save(receipt,dict(digest=token(log),**hours))
        require(token(read(path))==read(receipt)["digest"],"history changed")
        print("finished",name,flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for p in ("folder","out","driver"):
        cli.add_argument("--"+p,type=Path,required=True)
    cli.add_argument("--study",action="store_true")
    run(**vars(cli.parse_args()))
