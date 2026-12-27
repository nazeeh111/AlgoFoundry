"""Independent audit of adaptive training for integer filter construction.

Verify every query against the physical equations. Reconstruct the loss
as events along a line, then sweep the cuts in feature order. The training
code first minimizes on compressed action columns. Here each action gives a
loss vector on *all* allowable splits. No learner or oracle imports.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from math import isfinite
from operator import mul
from pathlib import Path
import runpy
import numpy as np

c = runpy.run_path(str(Path(__file__).with_name("centering.py")))
read,check,token,raw = [c[k] for k in ("read","check","token","raw")]
SENSORS = ("mean","largest","smallest","spread")
CHARTS = ("incident","dual")
UNIT = 32768
METHODS = ("conditional","fixed","incident","dual","opposite","permuted")


def known_keys():
    return list(c["f"]["keys"](False))+list(c["s"]["s"]["keys"](False))


def measure(row,doc,system):
    basis,goal,base,cols = system
    g = 1<<doc["bits"]
    w = doc["spec"]["noise"]
    high = F(doc["real"])*g*(1+F(doc["spec"]["tolerance"]))
    check(row["limit"]==int(high) and high>0,"cap")
    prices = []
    target = [v*g for v in goal]
    for coords in row["coords"]:
        check(len(coords)==len(cols) and all(type(z) is int for z in coords),"coordinates")
        x = [v*g for v in base]
        for d,z in zip(cols,coords,strict=True):
            if z:
                x = [a+b*z for a,b in zip(x,d,strict=True)]
        check([sum(map(mul,q,x)) for q in basis]==target,"wrong response")
        price = sum(map(mul,w,map(abs,x)))
        check(price>=F(doc["real"])*g,"better than continuous optimum")
        prices.append(price)
    return prices


def choose(r,features,weights):
    name,threshold = weights["feature"],weights["threshold"]
    side = "high" if name and features[name]>threshold else "low"
    geom,tick = weights[side]
    for end,i,j in r["ranges"][CHARTS.index(geom)]:
        if tick<=end:
            return i,j
    raise ValueError("tick outside support")


def segments(row,flags,g):
    """Emit changes at left endpoints rather than right boundaries."""
    previous = 0
    left = 0
    for last,i,j in row["ranges"][g]:
        loss = (1+int(flags[j])) if flags[i] else 0
        if loss!=previous:
            yield left,loss-previous
        left = last+1
        previous = loss


def sweeps(series,styles,unit):
    """Vector per distinct action response in strict canonical order."""
    n = len(series)
    check(n<=8192 and n>0,"int16 capacity")
    values,order,widths = [],[],[]
    for g in styles:
        trace = {}
        trace[0] = []
        for i,row in enumerate(series):
            for tick,delta in row[g]:
                trace.setdefault(tick,[]).append((i,delta))
        starts = sorted(trace)
        block = np.zeros((len(starts),n),dtype=np.int16)
        for k,(a,end) in enumerate(zip(starts,starts[1:]+[2*unit+1],strict=True)):
            for i,delta in trace[a]:
                block[k,i] += delta
            tick = sorted((a,unit,end-1))[1]
            order.append((abs(unit-tick),g,tick))
            widths.append(end-a)
        np.cumsum(block,axis=0,out=block)
        check(block.min()>=0 and block.max()<=2,"invalid loss")
        values.append(block)
    indices = sorted(range(len(order)),key=order.__getitem__)
    A = np.concatenate(values)[indices]
    actions = [[CHARTS[order[i][1]],order[i][2]] for i in indices]
    return A,actions,np.array(widths,dtype=np.int64)[indices]


def minimize(series,features,method,unit=UNIT):
    """Independent exact solution, including canonical tie resolution."""
    n = len(series)
    styles = {"incident":[0],"dual":[1]}.get(method,[0,1])
    A,actions,widths = sweeps(series,styles,unit)
    total = A.sum(1)
    fixed = int(total.argmin())
    best = int(total[fixed])
    summary = [dict(feature=None,loss=best,tied_actions=int(sum(widths[total==best])))]
    winner = (best,-n,0,0)
    params = dict(feature=None,threshold=None,unit=unit,low=actions[fixed],high=actions[fixed])
    for f,sensor in enumerate(() if method=="fixed" else SENSORS):
        pairs = sorted((d[sensor],i) for i,d in enumerate(features))
        x,seq = zip(*pairs)
        ids = [i for i in range(1,n) if x[i-1]!=x[i]]
        if not ids:
            continue
        # For each tick accumulate the two sides independently. Choose
        # the first minimum in global tie order even at singleton cells.
        low = np.full(n,2*n+1,dtype=np.int32)
        high = low.copy()
        li = np.zeros(n,dtype=np.int32)
        hi = li.copy()
        for start in range(0,len(A),2048):
            sub = A[start:start+2048,seq].T
            for data,sums,ix in ((sub,low,li),(sub[::-1],high,hi)):
                cumulative = data.cumsum(0,dtype=np.int16)
                idx = cumulative.argmin(1)
                val = cumulative[np.arange(n),idx]
                change = val<sums
                ix[change] = idx[change]+start
                sums[change] = val[change]
        loss,imbalance,split = min((int(low[k-1]+high[n-k-1]),abs(n-2*k),k) for k in ids)
        summary.append(dict(feature=sensor,loss=loss,split=split))
        rank = (loss,imbalance,f,split)
        if rank<winner:
            winner = rank
            params = dict(feature=sensor,threshold=(x[split-1]+x[split])//2,unit=unit,
                          low=actions[li[split-1]],high=actions[hi[n-split-1]])
    return dict(weights=params,floor=winner[0],alternatives=summary)


def cheapest(rows,features,labels,method,unit=UNIT):
    inv = method=="opposite"
    series = []
    for r,seen in zip(rows,labels,strict=True):
        flags = [seen.get(i,inv)!=inv for i in range(len(r["coords"]))]
        series.append([list(segments(r,flags,g)) for g in range(2)])
    return minimize(series,features,method,unit)


def replay(part,method,rows,prices,known,unit=UNIT):
    """Disallow a history that inspected any unchosen or redundant price."""
    n = part["n"]
    inv = method=="opposite"
    features = [r["features"] for r in rows]
    if method=="permuted":
        keys = [sha256(("permuted/"+r["key"]).encode()).hexdigest() for r in rows]
        features = [f for _,f in sorted(zip(keys,features,strict=True))]
    log = []
    trace = part["trace"]
    check(n==len(rows)==len(prices)==len(known) and trace,"incomplete stage")
    for step,entry in enumerate(trace,1):
        proposed = cheapest(rows,features,known,method,unit)
        asks = []
        loss = 0
        for i,(r,x) in enumerate(zip(rows,features,strict=True)):
            for j in choose(r,x,proposed["weights"]):
                if j not in known[i]:
                    p = prices[i][j]
                    log.append(p)
                    known[i][j] = p>r["limit"]
                    asks.append([i,j,int(known[i][j])])
                if known[i][j]==inv:
                    break
                loss += 1
        check(entry==dict(proposed,asks=asks,loss=loss),"incorrect history at "+str(step))
        bound = proposed["floor"]
        check(bound<=loss and (bound==loss)==(step==len(trace)),"incorrect stop")
    total = sum(map(len,known))
    check(part["queries"]==total and log==part["prices"] and
          part["weights"]==proposed["weights"],"stage totals")
    # Forget the observed states. Reveal the entire population only for
    # this audit and check both empirical risk and the final action.
    full = [{k:v>r["limit"] for k,v in enumerate(table)}
            for r,table in zip(rows,prices,strict=True)]
    target = cheapest(rows,features,full,method,unit)
    check(target["floor"]==loss and target["weights"]==part["weights"],"exhaustive discrepancy")
    return dict(n=n,observed=total,new=len(log),available=sum(map(len,prices)),
                rounds=len(trace),minimum=loss,weights=target["weights"],
                oracle=target["alternatives"])


def deployed(rows,prices,policy):
    counts = {}
    outcomes = []
    for r,cost in zip(rows,prices,strict=True):
        first,second = choose(r,r["features"],policy)
        k = (1+int(cost[second]>r["limit"])) if cost[first]>r["limit"] else 0
        outcomes.append(k)
        for group in ("total",r["key"].split("-")[0]):
            counts.setdefault(group,Counter()).update(
                tasks=1,failures=k,direct=int(k==0),retry=int(k==1),unsolved=int(k==2))
    return counts,outcomes


def audit_run(src,receipt,rows,prices,method):
    ends = [216,432,624,816] if method=="conditional" else [816]
    check(src["method"]==method and len(src["stages"])==len(ends),"method")
    check(token(src)==receipt["check"] and len(receipt["fits"])==len(ends),"timing signature")
    known = []
    results = []
    for n,part,tm in zip(ends,src["stages"],receipt["fits"],strict=True):
        check(set(tm)=={"cpu","wall"} and all(isfinite(t) and t>=0 for t in tm.values()),
              "nonfinite work")
        known.extend({} for _ in range(n-len(known)))
        result = replay(part,method,rows[:n],prices[:n],known)
        results.append(result)
        print("verified",method,n,result["observed"],result["minimum"],flush=True)
    return known,results


def solution(key,doc):
    if "x" in doc:
        return doc["x"]
    record = read(Path("results/fields/cases")/(key+".json"))
    return record["unknown"]["ascending"]["numerator"]


def audit(inputs,folder,proofs,models,timings):
    names = known_keys()
    check(len(names)==len(set(names))==816,"population")
    statements = read(inputs)
    check(len(names)==len(statements),"input count")
    rows,prices,saved = [],[],[]
    totals = Counter()
    for key,r in zip(names,statements,strict=True):
        record = read(folder/(key+".json"))
        doc,world = c["proof"](key)
        check(r==dict(key=key,spec=doc["spec"],bits=doc["bits"]),"contaminated input")
        receipt = read(proofs/(key+".json"))
        check(record["key"]==key and record["source"]==token(r)
              and receipt["signature"]==token(record) and record["unit"]==UNIT,"stale chart")
        check(receipt["proposals"]==len(record["coords"]),"missing price")
        rows.append(record)
        p = measure(record,doc,world)
        prices.append(p)
        totals.update(proposals=len(p),intervals=receipt["intervals"],ticks=receipt["ticks"],
                      cells=sum(record["cells"]),unavailable=int(min(p)>record["limit"]),
                      never_first=int(all(p[i]>record["limit"]
                                          for parts in record["ranges"] for _,i,_ in parts)))
        # The previous constructive certificate may supply a success.
        # Positive labels have no effect on the optimistic lower bound.
        old = solution(key,doc)
        size = len(world[3])
        index = next((i for i,z in enumerate(record["coords"]) if old[-size:]==z),None)
        if index is not None:
            check(p[index]<=record["limit"],"invalid witness")
        saved.append(index)
        if len(rows)%48==0:
            print("priced",len(rows),flush=True)
    inputs_hash,traces_hash = token(statements),token(rows)
    summary,deploy,previous = {},{},{}
    policies = {"centroid":dict(feature=None,threshold=None,unit=UNIT,
                                low=["incident",UNIT],high=["incident",UNIT])}
    policies["vertex"] = dict(policies["centroid"],low=["incident",0],high=["incident",0])
    for name in METHODS:
        src,tm = (read(directory/(name+".json")) for directory in (models,timings))
        check(src["inputs"]==inputs_hash and src["traces"]==traces_hash,"fit signature")
        known,stages = audit_run(src,tm,rows,prices,name)
        summary[name] = stages
        for stage in stages:
            tag = name if stage["n"]==816 else "after-"+str(stage["n"])
            policies[tag] = stage["weights"]
        if name!="opposite":
            previous[name] = sum(i in key for i,key in zip(saved,known,strict=True))
    labels = {}
    for name,policy in policies.items():
        deploy[name],labels[name] = deployed(rows,prices,policy)
    totals["witness_available"] = sum(i is not None for i in saved)
    return dict(inputs=inputs_hash,traces=traces_hash,training=summary,
                totals=totals,savings_from_prior_success=previous,development=deploy,
                failures=labels,price_table=token(prices))


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    for item in ("inputs","folder","proofs","models","timings","out"):
        p.add_argument("--"+item,type=Path,required=True)
    args = vars(p.parse_args())
    dest = args.pop("out")
    result = audit(**args)
    with dest.open("xb") as fp:
        fp.write(raw(result))
    print(result["totals"])
    print({k:r["total"]["failures"] for k,r in result["development"].items()})
