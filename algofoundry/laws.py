"""Learn homogeneous rational maps by exact updates to a space of weights."""
from collections import Counter
from fractions import Fraction as Q
from functools import lru_cache
from itertools import combinations_with_replacement
from math import gcd,lcm,prod,exp
from .interaction import dot,number,require,encode
from .realize import free,join,parents,Observations


@lru_cache(None)
def monomials(n,k):
    return tuple(combinations_with_replacement(range(n),k))


def kernel(x,k):
    return [prod(x[i] for i in a) for a in monomials(len(x),k)]


def primitive(row):
    d=gcd(*row)
    if not d:
        return row
    if next(a for a in row if a)<0:
        d=-d
    return [z//d for z in row]


def integer(row):
    if all(type(v) is int for v in row):
        return primitive(row)
    d=lcm(*(v.denominator for v in row))
    return primitive([int(d*v) for v in row])


class EquationFit:
    """A measurement gives one homogeneous linear constraint on weights.

    Start with an unrestricted integer basis. After a novel observation,
    intersect its rational span with the hyperplane of zero residual.
    Retain primitive integer columns so exports need no numeric tolerance.
    """
    def __init__(self,n=6,degree=3):
        self.n=n
        self.degree=degree
        width=len(monomials(n,degree))+len(monomials(n,degree-1))
        self.basis=[[int(i==j) for i in range(width)] for j in range(width)]
        self.history=[]

    def update(self,x,y):
        require(len(x)==self.n,"query dimension")
        row=integer(kernel(x,self.degree)+[-y*t for t in kernel(x,self.degree-1)])
        errors=[dot(row,b) for b in self.basis]
        active=[i for i,a in enumerate(errors) if a]
        if active:
            k=min(active,key=lambda i:(abs(errors[i]),i))
            scale=errors[k]
            anchor=self.basis[k]
            for j in active:
                if j!=k:
                    self.basis[j]=primitive([a*scale-b*errors[j] for a,b in zip(self.basis[j],anchor)])
            self.basis.pop(k)
        else:
            k=None
        self.history.append(dict(left=len(self.basis),pivot=k))

    def state(self):
        return dict(inputs=self.n,degree=self.degree,observations=len(self.history),
                    remaining=len(self.basis),weights=self.basis[0] if len(self.basis)==1 else None)

    def snapshot(self):
        return dict(**self.state(),space=self.basis.copy())


def predict(model,x):
    if model is None or model["remaining"]!=1:
        return None
    require(len(x)==model["inputs"],"predictor dimension")
    k=model["degree"]
    weights=model["weights"]
    top=kernel(x,k)
    bot=kernel(x,k-1)
    a=dot(weights[:len(top)],top)
    b=dot(weights[len(top):],bot)
    return number(Q(a,b)) if b else None


def path(n):
    t=()
    for _ in range(n-1):
        t=(t,)
    return free(t)


def star(leaves):
    return free(((),)*leaves)


def arms(*lengths):
    def stem(n):
        t=()
        for _ in range(n-1):
            t=(t,)
        return t
    return free(tuple(stem(n) for n in lengths))


@lru_cache(None)
def parts(tree):
    """Linear change of variables using *only* ordinary evaluations.

    Each nontrivial connected proper edge subset omits a pendant edge.
    Inclusion-exclusion discards it. Removed singleton scores cancel for
    at least two different pendant edges.
    """
    p=parents(tree)
    require(len(p)>=3,"use at least two edges")
    adj=[[] for _ in p]
    for v,j in enumerate(p):
        if j>=0:
            adj[v].append(j)
            adj[j].append(v)
    leaves=[i for i,a in enumerate(adj) if len(a)==1]
    root=next(i for i,a in enumerate(adj) if len(a)>=2)
    terms=Counter()
    for mask in range(1<<len(leaves)):
        off={v for j,v in enumerate(leaves) if mask>>j&1}
        def branch(v,u):
            return tuple(sorted(branch(j,v) for j in adj[v] if j!=u and j not in off))
        terms[free(branch(root,-1))]+=(-1)**len(off)
    require(terms.pop(tree)==1,"invalid pendant expansion")
    return tuple((k,v) for k,v in terms.items() if v)


P=tuple(path(i) for i in range(1,7))
Y=(arms(1,1,1),arms(1,1,2),arms(1,2,2),arms(2,2,2))
S=tuple(star(i) for i in range(2,6))
D=free(((),(),((),())))
TABLES={Y[2]:P[2:]+Y[:2], Y[3]:P[2:]+Y[1:3], D:S+(P[3],Y[1])}


def connected(tree,raw):
    return raw[tree]+sum(n*raw[t] for t,n in parts(tree))


def direct_formula(x):
    """Classical two-mode extrapolation with the multiplier assumption."""
    a,b,c,d,e,f=x
    bottom=a*c-b*b
    return number(Q((c*c-b*d)*e+(a*d-b*c)*f,bottom)) if bottom else None


def aligned(model,x):
    """Let an eight-input raw-score rule use the same known change of basis.

    Synthesize an ordinary profile with zero vertex and edge terms,
    transform it back after evaluation. No additional labels are taken.
    """
    raw={P[0]:0,P[1]:0}
    for t,c in zip(TABLES[Y[2]],x,strict=True):
        raw[t]=c-sum(k*raw[q] for q,k in parts(t))
    value=predict(model,[raw[t] for t in P+Y[:2]])
    return None if value is None else value+sum(k*raw[q] for q,k in parts(Y[2]))


class Completion(Observations):
    """Insert an algebraic guess before asking the scalar oracle.

    The ledger distinguishes an actual measurement from an inferred value.
    Dependencies are fetched through the same cache and charged if new.
    """
    def __init__(self,oracle,model):
        super().__init__(oracle)
        self.model=model
        self.predictions=[]

    def obtain(self,tree):
        return self(tree)

    def value(self,tree):
        return self.obtain(tree)+sum(k*self.obtain(t) for t,k in parts(tree))

    def __call__(self,*trees):
        if None not in trees:
            key=free(join(*trees))
            if key not in self.cache and key in TABLES and self.model is not None:
                source=TABLES[key]
                bridge=(isinstance(self.model,dict) and self.model.get("align",False))
                raw=(self.model!="formula" and self.model["inputs"]==8 and not bridge)
                if raw and key!=Y[2]:
                    return super().__call__(*trees)
                x=([self.obtain(t) for t in P[:2]+source] if raw else [self.value(t) for t in source])
                guess=(direct_formula(x) if self.model=="formula" else
                       aligned(self.model,x) if bridge else predict(self.model,x))
                if guess is not None:
                    label=guess if raw else guess-sum(k*self.obtain(t) for t,k in parts(key))
                    self.cache[key]=label
                    self.predictions.append(dict(pattern={Y[2]:"122",Y[3]:"222",D:"22"}[key],
                                                 inputs=encode(x),predicted=encode(guess),label=encode(label)))
        return super().__call__(*trees)


def features(stats):
    # Swap odd features and a free intercept. A swap changes which
    # measurement is preferred, but need not change the final fit.
    a,b,d,u,v=stats
    def squash(z):
        return float(z/(1+abs(z)))
    return (1.0,squash(u)-squash(v),squash(abs(u))-squash(abs(v)),
            squash(u*d)-squash(v*d),squash(u*u)-squash(v*v),
            (float(abs(u)-abs(v)))/(1+float(abs(u)+abs(v))),
            float(u-v)/(1+float(abs(u)+abs(v))))


def choice(weights,stats):
    return "path" if dot(weights,features(stats))>=0 else "fork"


def step(weights,stats,answer,t):
    row=features(stats)
    prob=1/(1+exp(-dot(weights,row)))
    rate=.16/(1+t/192)**.5
    return [a+rate*((answer-prob)*v-.002*a) for a,v in zip(weights,row)]
