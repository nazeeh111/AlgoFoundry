"""Independently solve the simultaneous tie-order game by branching on payments.

This verifier does not enumerate pairs of failure traces or optimize a
soft precedence objective. It processes one actor at a time, remembering
all implied tie comparisons that might affect its opponent. Each leaf
contains an actual total cost for both actors and a common partial order.
"""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from itertools import product
from pathlib import Path
import runpy

p=runpy.run_path(str(Path(__file__).with_name("order_panel.py")))
q,v=p["q"],p["v"]
read,check,digest,raw=(p[k] for k in ("read","check","digest","raw"))


def constrain(graph,edges):
    """Persistent transitive closure of comparisons, or None for a cycle."""
    if not edges:
        return graph
    out=graph.copy()
    for before,after in edges:
        if before in out.get(after,()) or before==after:
            return None
        if after in out.get(before,()):
            continue
        right=out.get(after,frozenset())|{after}
        for key in [before]+[u for u,x in out.items() if before in x]:
            out[key]=out.get(key,frozenset())|right
    return out


def evaluate(name,record,registry,logged):
    keys=record["traces"]
    truth={}
    for i,(r,z) in enumerate(zip(keys,record["calibration"],strict=True)):
        for j,u in enumerate(r["programs"]):
            truth[i,j]=z["pay"][u]>z["limit"]
    rows=[dict(row,coords=list(range(len(row["programs"])))) for row in keys]
    profile=[r["features"] for r in rows]
    design=[q["compute"](r) for r in keys]
    seed=registry["seed"]+"/"+name
    tie=lambda z:(sha256((seed+"/tie/%d/%d"%z).encode()).digest(),z)

    @lru_cache(None)
    def result(failed):
        disclosed=[{} for r in rows]
        for i,j in failed:
            disclosed[i][j]=True
        chosen=v["cheapest"](rows,profile,disclosed,"conditional",rows[0]["unit"])
        guides=[v["choose"](r,r["features"],chosen["weights"]) for r in rows]
        return chosen["floor"],guides

    @lru_cache(None)
    def scores(policy,bad):
        floor,live=result(bad)
        score={}
        for i,ab in enumerate(live):
            for j in ab:
                item=i,j
                if item not in bad:
                    x=design[i][j]
                    if policy=="impact":
                        nextcost,other=result(bad|{item})
                        score[item]=((nextcost-floor)*(1+len(rows))+sum(
                            a!=b for a,b in zip(live,other,strict=True)))*10001-x[13]
                    else:
                        score[item]=sum(u*w for u,w in zip(x,registry["actors"][policy],strict=True))
                    break
        return score

    def replay(policy,order):
        rank={u:k for k,u in enumerate(order)}
        check(len(rank)==len(order)==len(truth) and set(rank)==set(truth),"unshared ordering")
        seen=set()
        bad=frozenset()
        while True:
            values=scores(policy,bad)
            pending=set(values)-seen
            if not pending:
                return len(seen)
            ask=min(pending,key=lambda item:(-values[item],rank[item]))
            seen.add(ask)
            if truth[ask]:
                bad=bad|{ask}

    def extend(policy,bad,good,arcs):
        values=scores(policy,bad)
        pending=set(values)-good
        if not pending:
            yield len(bad)+len(good),arcs
            return
        maximum=max(values[t] for t in pending)
        pool=sorted(t for t in pending if values[t]==maximum)
        positive=[z for z in pool if not truth[z]]
        negative=[z for z in pool if truth[z]]
        if not negative:
            # No action in the best group can affect the next fit.
            yield from extend(policy,bad,good.union(pool),arcs)
            return
        for reject in negative:
            for include in product((0,1),repeat=len(positive)):
                paid={z for z,flag in zip(positive,include,strict=True) if flag}
                # A chosen failure must be earlier than every tied
                # unbought offer. All newly paid successes precede it.
                required=[(z,reject) if z in paid else (reject,z) for z in pool if z!=reject]
                after=constrain(arcs,required)
                if after is not None:
                    yield from extend(policy,bad|{reject},good|paid,after)

    cost,visits=set(),0
    empty=frozenset()
    for a,arcs in extend("direct-4",empty,empty,{}):
        for b,_ in extend("impact",empty,empty,arcs):
            visits+=1
            cost.add(a-b)
    prior=sorted(truth,key=tie)
    offline=replay("direct-4",prior)-replay("impact",prior)
    check(offline==logged["reference"] and offline in cost,"registered outcome")
    witnesses=[]
    for key,left,right,bound in (("positive","direct-4","impact",max(cost)),
                                 ("negative","impact","direct-4",-min(cost))):
        claim=logged[key]
        order=list(map(tuple,claim["order"]))
        u,z=replay(left,order),replay(right,order)
        check((u,z,u-z)==(claim["first"],claim["second"],claim["delta"]) and
              u-z==bound,"attainability or sharpness")
        witnesses.append(order)
    witnesses.extend(sorted(truth,key=lambda z:(truth[z]==flag,tie(z))) for flag in (False,True))
    contrast=[replay("direct-4",t)-replay("direct-3",t) for t in witnesses]
    check(contrast==logged["earlier"],"checkpoint witness")
    check(logged["positive"]["compatible"]==logged["negative"]["compatible"] and
          1<=logged["positive"]["compatible"]<=visits,"incompatible trace count")
    result.cache_clear()
    scores.cache_clear()
    return dict(payments=visits,differences=sorted(cost),minimum=min(cost),maximum=max(cost),
                recorded=offline,earlier_examples=[min(contrast),max(contrast)])


def main(root,source,timing,out):
    doc=read(source)
    elapsed=read(timing)
    rawstudy=read(root/"study.json")
    proof=read(root/"study-proof.json")
    study=read(root/"study-check.json")
    registry=rawstudy["experiments"]["registry"]
    check(doc["original"]==digest(study) and digest(doc)==elapsed["source"] and
          digest(registry)==study["registry"],"different study")
    results={}
    check(set(rawstudy["inputs"])==set(doc["episodes"])==set(elapsed["times"])==
          set(study["episodes"])==set(proof["groups"]) and len(doc["episodes"])==84,"missing case")
    for key,x in rawstudy["inputs"].items():
        check(digest(x)==proof["groups"][key]["digest"] and key==x["name"],"input binding")
        p["p"]["validate_time"](elapsed["times"][key])
        stats=study["episodes"][key]["actors"]
        check(stats["direct-4"]["price"]-stats["impact"]["price"]==doc["episodes"][key]["reference"],
              "studied tie order")
        results[key]=evaluate(key,x,registry,doc["episodes"][key])
        if len(results)%6==0:
            print("verified",len(results),flush=True)
    totals={}
    for group in ("pm25","dewpoint","all"):
        episodes=[x for k,x in results.items() if group=="all" or k.endswith(group)]
        # All attainable total differences by Minkowski addition of
        # the independent sets of possible differences for each month.
        possible={0}
        for row in episodes:
            possible={s+d for s in possible for d in row["differences"]}
        table={key:p["flip"]([x[key] for x in episodes]) for key in ("minimum","recorded","maximum")}
        table.update(attainable=sorted(possible),earlier_examples=[
            sum(x["earlier_examples"][j] for x in episodes) for j in (0,1)])
        totals[group]=table
        print(group,min(possible),max(possible),len(possible),table["earlier_examples"])
    with out.open("xb") as f:
        f.write(raw(dict(source=digest(doc),episodes=results,totals=totals)))


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path("results/experiment-order"))
    for k in ("source","timing","out"):
        parser.add_argument("--"+k,type=Path,required=True)
    main(**vars(parser.parse_args()))
