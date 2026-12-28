"""Summarize verified costs and the programs held after each common budget."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from .tile_catalog import FIXTURE,save,token
from .tile_panel import read
from algofoundry.tiles import require


def test(delta):
    """Count sign assignments at least as favorable as observed, dropping zeros."""
    dist={0:1}
    for d in delta:
        if d:
            nxt=Counter()
            for v,count in dist.items():
                nxt[v+d]+=count
                nxt[v-d]+=count
            dist=nxt
    total=sum(delta)
    wins=sum(x>0 for x in delta)
    losses=sum(x<0 for x in delta)
    tail=sum(val for k,val in dist.items() if k>=total)
    return dict(pairs=len(delta),wins=wins,losses=losses,saved=total,
                numerator=tail,denominator=sum(dist.values()))


def totals(entries):
    columns=("price","rejected","probes")
    result={k:sum(r[k] for r in entries) for k in columns}
    result["fits"]=len(entries)+result["rejected"]
    for key in ("final","curve"):
        r=[item[key] for item in entries]
        if key=="final":
            result[key]=list(map(sum,zip(*r,strict=True)))
        else:
            result[key]=[list(map(sum,zip(*vs,strict=True))) for vs in zip(*r,strict=True)]
    return result


def summary(group,keys,target):
    data={p:[group[k][p] for k in keys] for p in group[keys[0]]}
    result={name:totals(entries) for name,entries in data.items()}
    paired={}
    for name,entries in data.items():
        if name==target:
            continue
        prices=[]
        quality=[]
        for x,y in zip(entries,data[target],strict=True):
            require(x["solution"]==y["solution"] and x["final"]==y["final"],"inconsistent solution")
            prices.append(x["price"]-y["price"])
            quality.append(x["curve"][2][0]-y["curve"][2][0])
        paired[name]=dict(price=test(prices),loss16=test(quality))
    return dict(n=len(keys),actors=result,comparisons=paired)


def verdict(groups,families):
    def beats(names,metric="price",shift=False):
        for family in families:
            section=groups[family+("-shift" if shift else "")]["comparisons"]
            for name in names:
                item=section[name][metric]
                if item["saved"]<=0 or 20*item["numerator"]>=item["denominator"]:
                    return False
        return True
    conventional=["hash","direct","predicted","memory","impact","hybrid"]
    training=["support","near","linear","permuted","remove-products"]
    earlier=["update-"+str(i) for i in range(2,7)]
    all_required=conventional+training+earlier+["mixed","forced","uncertainty","first-both"]
    result=dict(transfer=beats(conventional),weights=beats(training),history=beats(earlier),
                chronology=beats(["mixed"]),panel=beats(all_required),
                shifted=beats(all_required,shift=True),quality=beats(all_required,"loss16"))
    return dict(**result,combined=all(result.values()))


def results(catalog,folder,checked):
    facts=read(catalog)
    assert_data=read(checked)
    require(assert_data["catalog"]==token(facts) and assert_data["budgets"]==[0,8,16,32,64],"audit")
    fixture=assert_data["seed"]==FIXTURE
    families=("line","ball") if fixture else ("rotor","cross")
    group=assert_data["groups"]
    main="support" if fixture else "learned"
    pieces={}
    for family in families:
        keys=sorted(k for k in group if k.startswith(family+"-"))
        require(len(keys)==(4 if fixture else 32),"population")
        pieces[family]=summary(group,keys,main)
        if not fixture:
            pieces[family+"-shift"]=summary(group,keys[16:],main)
            pieces[family+"-regular"]=summary(group,keys[:16],main)
    pieces["all"]=summary(group,sorted(group),main)
    bill={}
    for name,digest in assert_data["measurements"].items():
        data=read(folder/(name+"-time.json"))
        require(token(data)==digest,"clock")
        rates={y for x,y in data["actor"].values()}
        require(len(rates)==1,"timer frequency")
        bill[name]=dict(ticks=sum(x for x,y in data["actor"].values()),rate=rates.pop(),
                        child=data["child_seconds"],parent_ns=data["parent_ns"])
    setup=read(folder/"setup.json")
    require(token(setup)==assert_data["setup"],"setup")
    status={} if fixture else verdict(pieces,families)
    return dict(source=token(assert_data),seed=assert_data["seed"],actor=main,
                groups=pieces,clocks=bill,setup=setup,decisions=status)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for k in ("catalog","folder","checked","out"):
        p.add_argument("--"+k,type=Path,required=True)
    args=vars(p.parse_args())
    dest=args.pop("out")
    report=results(**args)
    save(dest,report)
    print(report["decisions"])
    print({a:v["price"] for a,v in report["groups"]["all"]["actors"].items()})
