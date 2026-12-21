"""Build a sufficient filter budget by eliminating one site and one coefficient at a time."""
from fractions import Fraction as F
from .scan import check

RULES=("first","cheap","savings","ratio","largest","late")


def options(order,sites,inv,images,direct):
    """Price the directions that leave all but one remaining site unchanged."""
    output=[]
    for i in range(len(sites)):
        mass=sum(abs(row[i]) for row in images)
        for j,h in enumerate(order):
            if inv[j][i]:
                price=mass/abs(inv[j][i])
                output.append((j,i,price,direct[h]))
    return output


def select(rule,candidates):
    def key(item):
        j,i,cost,basic=item
        if rule=="first":
            return j,cost
        if rule=="late":
            return -j,cost
        if rule=="cheap":
            return cost,
        if rule=="savings":
            return cost-basic,cost
        if rule=="ratio":
            return cost/basic,cost
        if rule=="largest":
            return -basic,cost
        raise ValueError("unknown pivot score")
    return min(candidates,key=key)


def eliminate(matrix,inv,j,i,drop=None):
    ratios=[p/inv[j][i] for p in inv[j]]
    return [[v-z*row[i] for u,(v,z) in enumerate(zip(row,ratios)) if u!=i]
            for k,row in enumerate(matrix) if k!=drop]


def construct(env,rule="savings"):
    s=len(env.a)
    active=list(range(s))
    sites=list(range(s))
    inv=[[a/p for a,p in zip(row,env.prices)] for row in zip(*env.reverse)]
    images=[[F(i==j) for j in range(s)] for i in range(s)]
    direct=[sum(abs(r)*p for r,p in zip(col,env.prices)) for col in zip(*env.forward)]
    order=[]
    lifts=[]
    total=0
    while active:
        choices=options(active,sites,inv,images,direct)
        j,i,cost,_=select(rule,choices) if isinstance(rule,str) else rule(active,sites,inv,images,direct,choices)
        total+=cost
        lift=[F(0)]*s
        for n,r in zip(active,inv):
            lift[n]=r[i]/inv[j][i]
        order.append(active.pop(j))
        sites.pop(i)
        lifts.append(tuple(lift))
        images=eliminate(images,inv,j,i)
        inv=eliminate(inv,inv,j,i,j)
    plan=env.assemble(order,lifts)
    check(plan.required==total,"incorrect pivot prices")
    return plan
