"""Read the public archive without extracting it. Tabulate all comparisons and failures."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from fractions import Fraction
from hashlib import sha256
from io import StringIO
from pathlib import Path
from zipfile import ZipFile
import csv
import json


def check(t,why):
    if not t:
        raise ValueError(why)


def save(dest,payload):
    if not dest.exists():
        with dest.open("xb") as f:
            f.write(payload)
    check(dest.read_bytes()==payload,"different "+dest.name)


def sign(blocks):
    """Negative signs select a subset of absolute changes below a threshold."""
    values=[abs(x) for x in blocks if x]
    limit=(sum(values)-sum(blocks))//2
    freq=[1]+[0]*limit
    for x in values:
        for j in range(limit,x-1,-1):
            freq[j]+=freq[j-x]
    return Fraction(sum(freq),1<<len(values))


def report(folder):
    def get(k):
        return json.loads((folder/(k+".json")).read_bytes())
    scores=get("scores")
    extended=get("frozen-scores")
    check(scores["groups"]==extended["groups"] and not scores["subset"],"source comparison")
    check(get("frozen-confirmed")["criteria"]==extended["criteria"] and
          get("confirmed")["criteria"]==scores["criteria"],"separate audits")
    details=defaultdict(Counter)
    losses={}
    with ZipFile(folder/"cases.zip") as z:
        inputs=json.loads(z.read("source/inputs.json"))
        check(inputs["seed"]==(folder/"seed.txt").read_text().strip(),"seed")
        for rec in inputs["tasks"]:
            key=rec["key"]
            case="local/"+key+".json"
            raw=z.read("panel/"+case)
            clock=json.loads(z.read("time/"+case))
            check(sha256(raw).hexdigest()==clock["checksum"],"time binding")
            runs=json.loads(raw)["runs"]
            check(len(runs)==54 and key not in losses,"group")
            costs={}
            for name,q in runs.items():
                x=q["trials"]
                check(len(x)==(1 if x[0]["success"] else 2),"trial budget")
                costs[name]=sum(not y["success"] for y in x)
            losses[key]=costs
            group=key.partition("-")[0]
            own=runs["learned"]["trials"]
            if len(own)<2:
                continue
            first,second=own
            changed=sum(a!=b for a,b in zip(first["coords"],second["coords"],strict=True))
            check(changed and (not second["success"] or second["cost"]<first["cost"]),"inconsistent retry")
            alt=[r["trials"] for name,r in runs.items() if name!="learned"]
            others_first=any(x[0]["success"] for x in alt)
            others_any=any(t["success"] for x in alt for t in x)
            d=details[group]
            d["attempts"]+=1
            d["successful"]+=int(second["success"])
            d["cheaper"]+=int(second["cost"]<first["cost"])
            d["equal"]+=int(second["cost"]==first["cost"])
            d["more_expensive"]+=int(second["cost"]>first["cost"])
            d["one_coordinate"]+=int(changed==1)
            d["same_first_as_centroid"]+=int(first["coords"]==runs["centroid"]["trials"][0]["coords"])
            if not second["success"]:
                d["unsolved"]+=1
                d["some_other_first"]+=int(others_first)
                d["some_other_either"]+=int(others_any)
                d["no_local_solution"]+=int(not others_any)
    check(len(losses)==960,"missing case")
    table=StringIO()
    out=csv.writer(table,lineterminator="\n")
    out.writerow(["panel","group","agent","cases","first","within_two","trials","unique",
                  "prefixes","loss","opponent_minus_learned","p_exact","passes"])
    for label,groups in [("local",scores["groups"]),("paired",extended["subset"])]:
        for key,summary in sorted(groups.items()):
            tag,_,profile=key.partition("-")
            rows=[k for k in losses if (label=="local" or k.split("-")[-2]=="0") and
                  (tag=="total" or (k.startswith(tag+"-") and (not profile or k.endswith("-"+profile))))]
            check(len(rows)==summary["n"],"roster "+key)
            for name,record in sorted(summary["agents"].items()):
                check(len(rows)*2-record["first"]-record["both"]==record["loss"] and
                      len(rows)*2-record["first"]==record["queries"],"failure accounting")
                effect=summary["comparisons"].get(name,{})
                if name!="qwen":
                    check(sum(losses[k][name] for k in rows)==record["loss"],"recorded loss")
                    if name!="learned":
                        blocks=Counter()
                        for k in rows:
                            blocks[k.rsplit("-",1)[0]]+=losses[k][name]-losses[k]["learned"]
                        p=sign(list(blocks.values()))
                        check(len(blocks)==effect["blocks"] and p==Fraction(effect["p"]) and
                              sum(blocks.values())==effect["savings"] and
                              (p<Fraction(1,20) and sum(blocks.values())>0)==effect["passes"],
                              "grouped test "+key+"/"+name)
                out.writerow([label,key,name,len(rows),*[record[k] for k in
                  ("first","both","queries","unique","prefixes","loss")],
                  *[effect.get(k,"") for k in ("savings","p","passes")]])
    return details,table.getvalue().encode()


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--base",type=Path,default=Path("results/instruments"))
    folder=p.parse_args().base
    counts,table=report(folder)
    save(folder/"comparisons.csv",table)
    save(folder/"failure-counts.json",(json.dumps(counts,sort_keys=True,indent=2)+"\n").encode())
    print(counts)
    print("records",len(table.splitlines())-1)
