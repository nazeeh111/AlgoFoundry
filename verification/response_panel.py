"""Independently reconstruct the instrument panel, paid choices and scores."""
from collections import defaultdict, Counter
from functools import lru_cache
from hashlib import sha256
from math import comb, lcm, prod
from pathlib import Path
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from verification.response_oracle import (archive, choice, digest, insist, learned_model,
                                           pack, possible)
from tools.response_lock import history, verify_events

ROOT = Path("results/response-test")
FAMILIES = ("series","nodes","layers","mixture")
LINEAR = ("initial","counts","paths","final","counts_alone","paths_alone","products_alone",
          "pooled","reverse","permuted","no_shift","no_time")
RULES = LINEAR+("neural","floor","strict_floor","period","shift","hybrid","forecast","retrieve","shuffle","adaptive")


def draw(seed, group, index, attempt):
    def number(i, bound):
        h = sha256("/".join(map(str, (seed,group,str(index).zfill(2),attempt,i))).encode())
        return int(h.hexdigest(),16)%bound
    if group=="series":
        return [number(i,11)+1 for i in range(3)]
    if group=="nodes":
        return [1+number(0,19), 1+number(1,17)]
    if group=="layers":
        left = number(0,7)
        return [left+1,(left+1+number(1,6))%7+1,number(2,7)+1,number(3,7)+1]
    insist(group=="mixture","unrecognized family")
    keep = []
    for i in range(3):
        active = sorted(set(range(1,14))-set(keep))
        keep.append(active[number(i,len(active))])
    return keep


def generate(name, settings, degree):
    """Series expansions, divided differences, forward particles and powers."""
    rows = [[0]*(r+1) for r in range(degree+1)]
    if name=="series":
        a,b,c = settings
        for j in range(degree+1):
            numer = [comb(j,i)*a**i for i in range(j+1)]
            den = [int(i==0) if j==0 else comb(j+i-1,i)*b**i
                   for i in range(degree-j+1)]
            value = 0
            for i in range(degree-j+1):
                value = c*value+sum(numer[x]*den[i-x] for x in range(min(i,j)+1))
                rows[j+i][j] = value
    elif name=="nodes":
        a,b = settings
        values = [i*i+a*i+b for i in range(degree+1)]
        for j in range(degree+1):
            pts = values[:j+1]
            den = [prod(x-y for y in pts if x!=y) for x in pts]
            d = lcm(*den)
            terms = [x**j*(d//v) for x,v in zip(pts,den)]
            for r in range(j,degree+1):
                val,rest = divmod(sum(terms),d)
                insist(rest==0,"nonintegral divided difference")
                rows[r][j] = val
                terms = [u*x for u,x in zip(terms,pts)]
    elif name=="layers":
        rows[0][0] = 1
        for t in range(degree):
            for j, v in enumerate(rows[t]):
                rows[t+1][j+1] += v
                rows[t+1][j] += settings[j&1]*v
                if j:
                    rows[t+1][j-1] += settings[2+(j&1)]*v
    elif name=="mixture":
        a,b,c = settings
        moments = [a**i+b**i-c**i for i in range(degree+1)]
        for t in range(degree+1):
            for j in range(t+1):
                rows[t][j] = comb(t,j)*moments[t-j]
    else:
        raise ValueError("unknown family")
    insist(all(r[-1]==1 for r in rows),"wrong diagonal")
    return rows


def roster(seed):
    previously = set()
    v = [1]
    for n in range(1,77):
        x = v+[0,0]
        v = [x[0]+x[1]]+[a+2*b+c for a,b,c in zip(x,x[1:],x[2:])]
        if n>=45:
            previously.add(digest(v))
    for group in FAMILIES:
        for i in range(64):
            n = 45+i//2
            for attempt in range(1000):
                values = draw(seed,group,i,attempt)
                rows = generate(group,values,n)
                tag = digest(rows[-1])
                if tag not in previously:
                    previously.add(tag)
                    break
            else:
                raise ArithmeticError("unable to create a fresh array")
            yield [group+"-"+str(i).zfill(2),n,values,attempt,tag,digest(rows)], rows


def weights():
    memory = archive("results/response/training.zlib")
    learned_model(memory)
    params = memory["policies"]
    insist(set(params)==set(LINEAR)|{"neural"},"wrong weights collection")
    store = []
    for stage,name,parm,n,h,log in memory["episodes"]:
        insist(7<=n<=44,"training order overlap")
        base,_,tried,_ = log
        if tried and min(r[1] for r in tried)<base:
            t,c,p,u,a = min(tried,key=lambda r:r[1])
            store.append((n,p,t))
    return params,store


def rounded_signal(integer):
    # Independent evaluation of the stated integer activation.
    d = 10**18
    x = min(abs(integer)*d//163840000,d//4)
    term = d
    for j in reversed(range(1,13)):
        term = d+term*x//j//d
    for _ in range(7):
        term = divmod(term**2,d)[0]
    value, remainder = divmod((term-d)*10**9,term+d)
    value += 2*remainder>=term+d
    return (-1 if integer<0 else 1)*value


def logits(method, f, params):
    w = params[method]["weights"]
    if method!="neural":
        return sum(a*b for a,b in zip(w,f,strict=True))
    result = 0
    for unit in range(8):
        num = w[-16+unit]*256 + sum(x*a for x,a in zip(f,w[unit:-16:8],strict=True))
        result += rounded_signal(num)*w[-8+unit]
    return result


def priorities(last, options, fitted):
    n = len(last)-1
    policies,store = fitted
    tag = digest(last)
    out = {mode:{} for mode in RULES}
    @lru_cache(None)
    def source(p):
        best = min((abs(pn-n),abs(pp-p)) for pn,pp,j in store)
        return [(pn,j) for pn,pp,j in store if (abs(pn-n),abs(pp-p))==best]
    for p,t,f,lb,zz in options:
        estimate = choice(p,zz,zz[-t-1:])[0]
        cost = f[23]+10*f[27]
        prev = min(10000*abs(time*n-den*t)//den for den,time in source(p))
        salt = int(sha256(f"{tag}/{t}".encode()).hexdigest(),16)
        scores = dict(floor=-cost, strict_floor=-256*(n+2)*lb-f[23],
                      period=30*f[7]-cost,
                      shift=20*(2*f[41]-f[40])-f[27], hybrid=44*f[7]+88*f[41]-cost-10*f[40],
                      retrieve=-prev, shuffle=salt, forecast=-(estimate*10000+lb),
                      adaptive=-(estimate*10000+lb))
        for mode in policies:
            scores[mode] = logits(mode,f,policies)
        for mode, score in scores.items():
            old = out[mode].get(t)
            key = (-score,p,-t)
            if old is None or key < old:
                out[mode][t] = key
    return out


def replay(mode, scores, prices, floors, base, certify):
    """Verify each next purchase locally against all available alternatives."""
    budget = len(prices) if certify else 4
    purchases = []
    incumbent = base
    for _ in range(budget):
        allowed = []
        for t in scores:
            if t in purchases or floors[t]>=incumbent[0]:
                continue
            value,p,j = scores[t]
            if mode=="adaptive":
                for old in purchases[-4:]:
                    error = prices[old][0]-scores[old][0]//10000
                    value += 2500*error//(abs(t-old)+1)
            allowed.append((floors[t] if certify else 0,value,p,j))
        if not allowed:
            break
        t = -min(allowed)[-1]
        purchases.append(t)
        cost,p,u = prices[t]
        if cost<incumbent[0]:
            incumbent = [cost,t,p,u]
    if certify:
        insist(all(t in purchases or v>=incumbent[0] for t,v in floors.items()),"unproved")
    return purchases, incumbent


def readout(rows, tag):
    # One arbitrary but legal vector sequence per supplied matrix. The proof
    # check below covers every input, including absent signs or channels here.
    n = len(rows)-1
    signal, z = [], []
    for i, row in enumerate(rows):
        v = int(sha256(f"diagnostic/{tag}/{i}".encode()).hexdigest(),16)
        c = v%4
        goal = [(-2,-1,1,2)[v//4%4] if k==c else 0 for k in range(4)]
        signal.append(goal)
        z.append([v-sum(row[j]*r[k] for j,r in enumerate(z)) for k,v in enumerate(goal)])
    return z, next(j for j,x in enumerate(signal[n]) if x)


def confirm(program, rows, z, label):
    cost,t,p,u = program
    taps = [(i,(u*x+(rows[t][i] if 0<=i<=t else 0))%p) for i,x in enumerate(rows[-1])]
    insist(sum(v!=0 for i,v in taps)==cost,"wrong number of reads")
    if t!=-1:
        insist(p>=11 and min(k*u%p for k in (1,-1,2,-2))>2,"unseparated pulse")
    else:
        insist(p>2 and u==1,"bad exact row")
    values = [sum(z[i][c]*w for i,w in taps if w)%p for c in range(4)]
    sizes = [min(v,p-v) for v in values]
    insist(sizes[label] > max(v for j,v in enumerate(sizes) if j!=label),"wrong channel")


def verify_trial(rows, cap, fitted, record):
    initial,m,grid,ops = possible(rows[-1],cap)
    free = [initial,-1,m,1]
    for p,t,f,lb in ops:
        if t==0:
            cost,u = choice(p,grid[p],[1])
            free = min(free,[cost,0,p,u])
    insist(record[:2] == [initial,free], "different baseline")
    prices, floors, live = {}, {}, []
    for p,t,f,lb in ops:
        if t and lb<free[0]:
            live.append((p,t,f,lb,grid[p]))
            cost,u = choice(p,grid[p],rows[t])
            insist(cost>=lb,"an attainable lower bound failed")
            prices[t] = min(prices.get(t,(initial+len(rows),0,0)),(cost,p,u))
            floors[t] = min(floors.get(t,len(rows)),lb)
    table = [[t,floors[t],*prices[t]] for t in sorted(prices)]
    optimum = min([free[0]]+[x[0] for x in prices.values()])
    priority = priorities(rows[-1],live,fitted)
    mandatory = {t for t in prices if floors[t]<optimum}
    oracle = len(mandatory)
    if optimum<min([free[0]]+[prices[t][0] for t in mandatory]):
        oracle += 1
    insist(record[2:5]==[optimum,oracle,table],"optimality or price mismatch")
    insist(set(record[-1])==set(RULES),"roster")
    executed = {tuple(free)}
    for mode, (probes, proof, programs) in record[-1].items():
        a, fourth = replay(mode,priority[mode],prices,floors,free,False)
        b, final = replay(mode,priority[mode],prices,floors,free,True)
        first = free
        if a:
            t = a[0]
            c,p,u = prices[t]
            if c<free[0]:
                first = [c,t,p,u]
        insist([probes,proof,programs]==[a,b,[first,fourth,final]], ("unpaid or wrong choice",mode))
        insist(final[0]==optimum and len(proof)>=oracle and mandatory<=set(proof), "certificate")
        executed.update(map(tuple,programs))
    z,label = readout(rows,digest(rows[-1]))
    for program in executed:
        confirm(program,rows,z,label)
    return len(executed)


def verify():
    seed = history()
    panel = archive(ROOT/"panel.zlib",mb=32)
    verify_events(seed,panel)
    trained = weights()
    counts = Counter()
    for (spec, result), (expected, matrix) in zip(panel,roster(seed),strict=True):
        insist(spec==expected,"draw or contamination")
        caps = [59,97] if spec[1]>=61 else [59]
        for task,cap in zip(result,caps,strict=True):
            counts["programs"] += verify_trial(matrix,cap,trained,task)
            counts["policy_tasks"] += len(RULES)
            counts["purchases"] += sum(len(x[0])+len(x[1]) for x in task[-1].values())
        counts["tasks"] += 1
        if counts["tasks"]%32==0:
            print(dict(counts),flush=True)
    return counts


if __name__=="__main__":
    print("replayed",dict(verify()))
