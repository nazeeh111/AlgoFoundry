import json
from algofoundry.cactus import *
def shrink(labels):
    labels=set(labels)
    while labels:
        bad=unsafe({k:0 for k in labels})[0]
        if set(bad)==labels:return bad
        labels=set(bad)
    return {}
def stats(c):
    return [(sig,b[0][1]) for sig,b in sorted(c.items())]
for label in [(2,3),(2,4),(2,3,4)]:
    active=list(sorted(k for k in signatures() if len(k) in label and all(x in label for x in k)))
    core=shrink(active)
    print('core',label,stats(core),flush=True)
    if len(label)==2:
        for n in range(1,len(core)+1):
            found=[]
            import itertools
            for subset in itertools.combinations(active,n):
                candidate=shrink(subset)
                if candidate:found.append((sum(z[0][1] for z in candidate.values()),subset))
            if found:
                print('minimum',min(found),flush=True)
                for sig,(cost,tree) in shrink(min(found)[1]).items():
                    print('tree',sig,cost,tree,flush=True)
                break
    elif core:
        for k in reversed(sorted(core,key=lambda x:(max(x),len(x),x))):
            smaller=shrink(set(core)-{k})
            if smaller:core=smaller
        print('pruned',stats(core),flush=True)
        for sig,(_,tree) in core.items():print(sig,tree,flush=True)
