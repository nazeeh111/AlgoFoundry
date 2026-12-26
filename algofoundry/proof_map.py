"""Learn the effect of an editable proof library on an order optimizer.

plan(values, witnesses) must minimize total reads with a fixed tie order
independent of library membership. This routine asks it for only the
upper corner of each distinct remaining interval of libraries. It
charges a lower corner using the same optimal plan. Equal losses settle
every intermediate library, including the canonical policy.
"""
from collections import Counter
from .query_order import Plan,teach
from .convex import require


def prices(seq,hit,masks):
    """Number of reads before each proof can first be used."""
    position=[0]*len(seq)
    for step,i in enumerate(seq,1):
        position[i]=step
    return {i:max(position[j] for j in seq if masks[i]>>j&1) for i in hit}


def contrasts(plan,values,masks,observed,mandatory,allowed):
    """Each possible saving is an OR over all proofs already available."""
    counts=Counter()
    cost=0
    for x,hits in zip(values,observed,strict=True):
        time=prices(plan.order(x),hits&allowed,masks)
        a=min((t for i,t in time.items() if i in mandatory),default=len(x))
        b=min(time.values(),default=len(x))
        cost+=b
        for step in range(b,a):
            row=tuple(sorted(i for i,t in time.items() if t<=step))
            counts[row]+=1
    return cost,counts


def compile_map(values,observed,masks,base,solver=teach):
    """Partition the Boolean cube. An index appears only where it can help."""
    require(values and len(values)==len(observed),"missing examples")
    d=len(values[0])
    require(all(len(x)==d for x in values),"unequal dimensions")
    all_rules=frozenset(range(len(masks)))
    required=frozenset(base)
    active=[frozenset(s) for s in observed]
    require(required<=all_rules and all(s<=all_rules for s in active) and
            all(type(m) is int and 0<m<1<<d for m in masks),"invalid support or rule")
    memo={}
    def visit(needed,allowed):
        if allowed not in memo:
            data=[(x,tuple(sorted({masks[i] for i in row&allowed})))
                  for x,row in zip(values,active,strict=True)]
            result=solver(data)
            memo[allowed]=len(memo),result
        idx,fit=memo[allowed]
        selected=Plan.load(fit["adaptive"])
        cost,terms=contrasts(selected,values,masks,active,needed,allowed)
        require(cost==fit["reads"][1],"solver and proof charges disagree")
        if not terms:
            return dict(fit=idx,loss=cost,coverage=1<<len(allowed-needed))
        gains=Counter()
        for group,mass in terms.items():
            for i in group:
                gains[i]+=mass
        pivot=min(gains,key=lambda i:(-gains[i],i))
        require(pivot in allowed-needed,"unchangeable proof")
        return dict(fit=idx,test=pivot,gap=sum(terms.values()),touches=gains[pivot],
                    absent=visit(needed,allowed-{pivot}),present=visit(needed|{pivot},allowed))
    root=visit(required,all_rules)
    return dict(root=root,base=sorted(required),rules=len(masks),
                solves=[dict(disabled=sorted(all_rules-high),fit=w) for high,(i,w) in memo.items()])


def resolve(table,enabled):
    """Choose the exact empirical minimizer for a set of optional proofs."""
    node=table["root"]
    choices=set(enabled)
    require(choices<=set(range(table["rules"])),"unknown proof")
    while "test" in node:
        node=node["present" if node["test"] in choices else "absent"]
    item=table["solves"][node["fit"]]
    return node["loss"],Plan.load(item["fit"]["adaptive"])
