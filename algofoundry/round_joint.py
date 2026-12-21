"""A joint diagnostic suggested by a three-coefficient failure of pair tests."""
from .scan import check
from .rounding import nearest,energies,features


def adjugate(K):
    # Fraction-free Gauss-Jordan. K is positive definite.
    n=len(K)
    a=[list(row)+[int(i==j) for j in range(n)] for i,row in enumerate(K)]
    last=1
    for j in range(n):
        p=a[j][j]
        check(p>0,"singular covariance")
        for i in range(n):
            if i!=j:
                v=a[i][j]
                a[i]=[(p*x-v*y)//last for x,y in zip(a[i],a[j])]
        last=p
    check(all(a[i][j]==last*(i==j) for i in range(n) for j in range(n)),"inverse")
    return [row[n:] for row in a]


def conditional_last(state,precision):
    """Round each coordinate last, given the independent rounding of all others.

    The free block of the original precision is the inverse conditional
    covariance up to scale. In particular no other order is executed here.
    """
    t=state.rounded()
    delta=[x*state.den-v for x,v in zip(t,state.mean)]
    result=[]
    for j,v in zip(state.labels,t):
        d=state.den*precision[j][j]
        diff=sum(precision[j][i]*y for i,y in zip(state.labels,delta))
        result.append(nearest(v*d-diff,d))
    return tuple(result)


def rank(state,precision,priority):
    now=state.rounded()
    last=conditional_last(state,precision)
    stable=[i for i in range(len(last)) if now[i]==last[i]]
    if not stable:
        stable=list(range(len(last)))
    if priority=="smallest":
        return min(stable,key=lambda i:state.cov[i][i])
    if priority=="tournament":
        _,e=energies(*state.continuous())
        def votes(i):
            pairs=[a-e[j][i] for j,a in enumerate(e[i])]
            return sum(int(x>1.e-9)-int(x< -1.e-9) for x in pairs)
        return min(stable,key=lambda i:(votes(i),state.cov[i][i]))
    if priority=="first":
        return stable[0]
    rows=features(state)
    return stable[priority([rows[j] for j in stable])]


def protect(opt,f,gain,priority):
    prec=adjugate(f.cov)
    state=f.at_gain(gain)
    values=[0]*len(state.mean)
    order=[]
    while state.labels:
        j=0 if len(state.labels)==1 else rank(state,prec,priority)
        i=state.labels[j]
        order.append(i)
        values[i],state=state.take(j)
    x=opt.spec.construct(values,gain)
    cost=opt.spec.test(x,gain)
    return dict(order=order,coords=values,x=x,cost=cost,success=cost<=gain*opt.limit)


def change_flags(current,precision):
    return [int(a!=b) for a,b in zip(current.rounded(),conditional_last(current,precision))]


def amended(opt,base,gain,actor,blank=False):
    """Matched-width actor. Substitute a single joint cue for the coordinate index."""
    precision=adjugate(base.cov)
    state=base.at_gain(gain)
    values=[0]*len(state.labels)
    order=[]
    while state.labels:
        j=0
        if len(state.labels)>1:
            rows=features(state)
            for row,flag in zip(rows,change_flags(state,precision)):
                row[7]=0. if blank else float(flag)
            j=actor(rows)
        i=state.labels[j]
        order.append(i)
        values[i],state=state.take(j)
    x=opt.spec.construct(values,gain)
    cost=opt.spec.test(x,gain)
    return dict(order=order,coords=values,x=x,cost=cost,success=cost<=gain*opt.limit)
