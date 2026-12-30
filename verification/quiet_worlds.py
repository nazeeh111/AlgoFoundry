"""Independent finite checks for the silence lower bounds.

Each nonempty source subset also has its own private nonquiet symbol.
Only shared symbols need to be listed explicitly. The checker allows
arbitrarily many sites when looking for a possible collision.
"""
from collections import deque
from itertools import combinations, product
from math import comb


def check(condition, reason):
    if not condition:
        raise ArithmeticError(reason)


def bits(mask):
    while mask:
        yield mask & -mask
        mask &= mask-1


def submasks(mask,limit):
    for k in range(1+min(limit,mask.bit_count())):
        for ids in combinations(bits(mask),k):
            yield sum(ids)


def collision(options, quiet):
    """Search for two complete histories with identical site emissions.

    The marked locations must differ. Start with those two sites and
    append pairs of nonmarked causes for a common symbol. Equal pairs can
    be postponed until the unused sets coincide. They can then be filled
    identically, since every cause has an available emission.
    """
    moves = {(x,y) for letters in [*options.values(),[0,*quiet]]
             for x,y in product(letters,repeat=2) if x!=y}
    switched = [(a,b) for a,b in moves if a&1 and not b&1]
    rest = [(a,b) for a,b in moves if not (a|b)&1]
    queue = deque((a|c,b|d) for a,b in switched for d,c in switched
                  if not (a&c or b&d))
    visited = set(queue)
    while queue:
        left,right = queue.popleft()
        if left==right:
            return True
        for a,b in rest:
            if not (left&a or right&b):
                pair = left|a,right|b
                if pair not in visited:
                    visited.add(pair)
                    queue.append(pair)
    return False


def check_witness(n,readings,options,hidden,route):
    check(len(route)==len(readings)==n, "route size")
    used = 0
    for x,mask in zip(readings,route,strict=True):
        check(mask in (options[x] if x else [0,hidden]), "symbol unavailable")
        check(not used&mask,"repeated event")
        used |= mask
    check(used==(1<<n)-1, "missing event")
    return next(i for i,v in enumerate(route) if v&1)


def addresses(n,k):
    """Every address through d can be indispensable under the order cap."""
    d = n-k-2
    full = (1<<n)-2
    for h in submasks(full,d):
        if not h:
            continue
        extra = sum(list(bits(full^h))[:d+1-h.bit_count()])
        large = h|extra
        b,c,*filler = bits(full^large)
        options = {"x":[b,b|1|extra],"y":[c,c|1]}
        options.update({f:[f] for f in filler})
        obs = ["x","y",*filler]+[0]*(n-k)
        for secret,x,y in ((h,b|1|extra,c),(large,b,c|1)):
            route = [x,y,*filler,secret]+[0]*(n-k-1)
            yield obs,options,secret,route


def opposing(n,k,t,*,compact=False):
    """Two equal-size answer classes with one hidden positive on each input."""
    d = n-k-2
    check(1<=t<=k//2 and d>=1,"invalid family")
    check(not compact or (n==2*k and t==1),"invalid compact family")
    b,c = 2,4
    u = tuple(1<<i for i in range(3,3+t))
    v = tuple(1<<i for i in range(3+t,3+2*t))
    f = ((1<<n)-1) ^ (8*4**t-1)
    tail = k-2*t
    flexible = [0] if compact else list(submasks(f,f.bit_count()))
    options = {"x":[b]+[1|b|i|z for i in u for z in flexible],
               "y":[c]+[1|c|i|z for i in v for z in flexible],
               "p":u, "q":v, "r":list(bits(f))}
    if compact:
        options["r"] += [i|j for i,j in combinations(bits(f),2)]
    options = {s:group for s,group in options.items() if group}
    obs = ["x","y"]+["p"]*(t-1)+["q"]*(t-1)+["r"]*tail+[0]*(n-k)
    for winner,hidden_pool in enumerate((v,u)):
        for single in hidden_pool:
            ua = u[0] if not winner else single
            va = single if not winner else v[0]
            for sub in submasks(f,d-1):
                spare = list(bits(f^sub))
                assigned = spare[:tail]
                if compact:
                    for j,mask in enumerate(spare[tail:]):
                        assigned[j] |= mask
                    left = 0
                else:
                    left = sum(spare[tail:])
                x,y = (b,c|1|va|left) if winner else (b|1|ua|left,c)
                route = [x,y,*[m for m in u if m!=ua],*[m for m in v if m!=va],
                         *assigned,single|sub]+[0]*(n-k-1)
                yield obs,options,single|sub,route


def sum_to(n,d):
    return sum(comb(n,h) for h in range(d+1))


def bounds(n,k):
    """Return count upper bound, constructive count lower bound and block size."""
    d = n-k-2
    if d<=0 or k==1:
        return 0,0,0
    upper = sum_to(n-1,d)-1
    lower,t = max((i*sum_to(n-3-2*i,d-1),i) for i in range(1,k//2+1))
    return upper,lower,t


def check_ratios(limit=96):
    # Independent table of partial binomial sums via Pascal's recursion.
    sums = [[1]*(limit+1)]
    for i in range(1,limit+1):
        above = sums[-1]
        sums.append([1]+[a+b for a,b in zip(above,above[1:])])
    tested = 0
    for n in range(5,limit+1):
        N = n-1
        for k in range(2,n-2):
            d = n-k-2
            t = 1 if 12*d>=N-3 else N//(4*d)
            check(1<=2*t<=k,"invalid block size")
            simple = t*sums[N-2-2*t][d-1]
            check(sums[N][d]-1<=16*simple,"factor 16")
            if n<=18:
                high,low,j = bounds(n,k)
                check(high==sums[N][d]-1 and simple<=low==j*sums[N-2-2*j][d-1],"bound")
            tested += 1
    return tested


def finite(check_decoders=None):
    counts = [0,0,0]
    for n in range(5,10):
        for k in range(2,n-2):
            high,_,_ = bounds(n,k)
            previous = None
            for j,(row,book,h,route) in enumerate(addresses(n,k)):
                check(not collision(book,[h]), "ambiguous order witness")
                i = check_witness(n,row,book,h,route)
                check(i==j%2,"wrong required answer")
                if i:
                    check(previous==(row,book) and h.bit_count()==n-k-1,"distinguishable")
                else:
                    previous = row,book
                if check_decoders:
                    check_decoders(n,row,book,h,i)
                counts[0] += 1
            check(j+1==2*high,"missing address")
            for t in range(1,1+k//2):
                for compact in ((False,True) if t==1 and n==2*k else (False,)):
                    worlds = {}
                    target = t*sum_to(n-3-2*t,n-k-3)
                    for row,book,h,route in opposing(n,k,t,compact=compact):
                        if not worlds:
                            public = row,book
                        check(public==(row,book) and h not in worlds,"public leak or repeated secret")
                        check(not collision(book,[h]), "ambiguous count witness")
                        i = check_witness(n,row,book,h,route)
                        worlds[h] = i
                        if check_decoders:
                            check_decoders(n,row,book,h,i)
                        counts[1+compact] += 1
                    check(len(worlds)==2*target and sum(worlds.values())==target,"unbalanced worlds")
                    if compact:
                        check(target==2**(n-6),"exponential example")
    print("Solvable instruments with opposite answers, address / count / compact",counts)
    print("Ratio checks",check_ratios())
    return counts


if __name__=="__main__":
    finite()
