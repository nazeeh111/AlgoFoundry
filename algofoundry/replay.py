"""Independent reconstruction of partial and terminal agent discoveries."""
from .matrix import validate


def ledger(t, trace):
    """Match by exact dictionary lookup and emit left-associated residual sums."""
    edges=set(t.edges)
    prefix,scatter=[],[]
    for reverse,a,b,x,y,z,n,_rank in trace:
        if not (reverse in (0,1) and n>=2):
            raise ValueError("malformed decision")
        if reverse:
            edges={(j,i,*p) for i,j,*p in edges}
        fresh=(t.m+len(scatter)) if reverse else (t.n+len(prefix))
        if not (0<=a<=b<fresh) or (a==b and (x,y,z)<=(0,0,0)):
            raise ValueError("invalid merge key")
        count=0
        for left in sorted(edges):
            i,j,u,v,w=left
            if left not in edges or j!=a:
                continue
            right=(i,b,u+x,v+y,w+z)
            if right in edges:
                edges.remove(left)
                edges.remove(right)
                edges.add((i,fresh,u,v,w))
                count+=1
        if count!=n:
            raise ValueError("claimed multiplicity not found")
        if reverse:
            scatter.append([a,b,x,y,z])
            edges={(j,i,*p) for i,j,*p in edges}
        else:
            prefix.append([a,b,x,y,z])
    bins=[[] for _ in range(t.m+len(scatter))]
    for i,j,x,y,z in sorted(edges):
        bins[i].append([j,x,y,z])
    ops=prefix[:]
    out=[]
    for i in range(len(bins)-1,-1,-1):
        terms=bins[i]
        a,x,y,z=terms[0]
        for b,u,v,w in terms[1:]:
            ops.append([a,b,u-x,v-y,w-z])
            a=t.n+len(ops)-1
        if i<t.m:
            out.append([a,x,y,z])
        else:
            r,s,u,v,w=scatter[i-t.m]
            bins[r].append([a,x,y,z])
            bins[s].append([a,x+u,y+v,z+w])
    p={"task":t.name,"inputs":t.n,"ops":ops,"out":out[::-1],"trace":trace}
    validate(t,p)
    return p


def history(t, p, indices=None):
    """Reconstruct selected cutoffs, or all if indices are omitted."""
    costs=p["curve"]
    if len(p["history"])+1!=len(costs) or costs[0]!=[1,t.direct]:
        raise ValueError("missing incumbent")
    trace=[]
    for idx,(keep,*extra) in enumerate(p["history"],1):
        if not 0<=keep<=len(trace):
            raise ValueError("invalid prefix")
        trace=trace[:keep]+extra
        steps,cost=costs[idx]
        if (not costs[idx-1][0]<steps<=p["states"] or cost>=costs[idx-1][1]
            or cost!=t.direct-sum(a[6]-1 for a in trace)):
            raise ValueError("invalid curve")
        if indices is None or idx in indices:
            if len(ledger(t,trace)["ops"])!=cost:
                raise ValueError("incorrect intermediate")
    if trace!=p["trace"] or costs[-1][1]!=len(p["ops"]):
        raise ValueError("final solution differs from archive")


TIMED=("frequency_starts","frozen_starts","dense_starts","final_starts","uct","adaptive")


def cutoffs(t, results, verify=True):
    budget=min(results[label]["search_us"] for label in TIMED)
    cost={}
    for label,p in results.items():
        times=p["times"]
        if len(times)!=len(p["curve"]) or times[0]!=0 or times[-1]>p["search_us"]:
            raise ValueError("invalid discovery clock")
        first=max(i for i,c in enumerate(p["curve"]) if c[0]<=1+len(t.edges))
        timed=max(i for i,v in enumerate(times) if v<=budget)
        last=len(p["curve"])-1
        if verify:
            history(t,p,{first,timed,last})
        cost[label]={"one":p["curve"][first][1],"three":p["curve"][last][1],
                     "cpu":p["curve"][timed][1],"limit_us":budget}
    return cost
