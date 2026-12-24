"""Fit shared distributions on prescribed binary decisions.

Only integer operations enter the feasibility test. No bound is put on
the number of possible mixture components or on their scales. The model
has the exact three nonnegative inputs of marginal.py. A decision has
two lists of integer sensor readings in units 1e-7.

Atom (x,y,z,d) represents (x/d,y/d,z/d). Column normalization by the
sum of all four coordinates compactifies the domain. Columns at d=0
are optimization devices only. A released policy has d>0 throughout.
"""
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import combinations
from math import gcd, lcm

SCALE = 10**7
THRESHOLD = 5
ORIGIN = (0, 0, 0, 1)
DIRECTIONS = ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0))


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def primitive(row):
    k = gcd(*row)
    require(k > 0, "zero homogeneous vector")
    return tuple(v//k for v in row)


def integer_mass(parameters):
    common = lcm(*(p.denominator for p in parameters))
    return primitive(tuple(int(p*common) for p in parameters))


@dataclass(frozen=True)
class Margin:
    """Positive means the specified action wins strictly after rounding."""
    offset: int
    terms: tuple

    @classmethod
    def from_inputs(cls, pair, want):
        require(len(pair) == 2 and want in (0, 1), "binary comparison expected")
        require(len(pair[0]) == len(pair[1]) > 0, "reading count")
        base = THRESHOLD if want == 0 else -THRESHOLD
        terms = Counter()
        for branch, rows in enumerate(pair):
            sign = 1 if branch != want else -1
            for row in rows:
                require(len(row) == 5 and all(type(a) is int and a >= 0 for a in row),
                        "expected integer magnitudes")
                h, g, u, p, f = row
                base += sign*g
                if u or p or f:
                    terms[u,p,f,h] += sign
        return cls.build(base, terms)

    @classmethod
    def build(cls, offset, terms):
        return cls(offset, tuple((a,b,c,h,r) for (a,b,c,h), r in sorted(terms.items()) if r))

    def at(self, atom):
        """Homogeneous extension of the score advantage to the closed cone."""
        x, y, z, den = atom
        ans = self.offset*den
        for a, b, c, h, sign in self.terms:
            g = a*x+b*y+c*z-h*den
            if g > 0:
                ans += sign*g
        return ans

    def expected(self, policy):
        """Exact advantage in real units. A policy contains positive integer masses."""
        require(policy, "empty distribution")
        total = 0
        norm = 0
        for p, z in policy:
            require(type(p) is int and p > 0 and len(z) == 4 and
                    all(type(x) is int and x >= 0 for x in z) and z[-1] > 0, "invalid atom")
            total += F(self.at(z)*p, z[-1])
            norm += p
        return total/(norm*SCALE)


def weighted(rows, weights):
    terms = Counter()
    offset = 0
    for m, w in zip(rows, weights, strict=True):
        if not w:
            continue
        offset += m.offset*w
        for a,b,c,h,r in m.terms:
            terms[a,b,c,h] += w*r
    return Margin.build(offset, terms)


def point(a, b, c):
    """Homogeneous intersection of three nonvertical or coordinate planes."""
    u,v,w,h = a
    i,j,k,l = b
    x,y,z,t = c
    d = u*(j*z-k*y) - v*(i*z-k*x) + w*(i*y-j*x)
    if not d:
        return None
    r = h*(j*z-k*y) - v*(l*z-k*t) + w*(l*y-j*t)
    s = u*(l*z-k*t) - h*(i*z-k*x) + w*(i*t-l*x)
    q = u*(j*t-l*y) - v*(i*t-l*x) + h*(i*y-j*x)
    if d < 0:
        r,s,q,d = -r,-s,-q,-d
    if min(r,s,q) < 0:
        return None
    return primitive((r,s,q,d))


def vertices(margins, negative=False):
    """All corner candidates. For a single maximum, negative hinges suffice."""
    planes = set(DIRECTIONS)
    for row in margins:
        for a,b,c,h,r in row.terms:
            # When h=0 the hinge is linear throughout the octant.
            if h and (not negative or r < 0):
                planes.add(primitive((a,b,c,h)))
    seen = set()
    for a,b,c in combinations(sorted(planes), 3):
        v = point(a,b,c)
        if v is not None and v not in seen:
            seen.add(v)
            yield v


def initial(rows):
    # All one-dimensional breakpoints, derived from the inputs.
    # A direction invisible in every score adds the zero column. It
    # cannot make any strict sign feasible and would hide negative margins.
    atoms = {ORIGIN}
    atoms.update(u for u in DIRECTIONS if any(row.at(u) for row in rows))
    for m in rows:
        for a,b,c,h,_ in m.terms:
            if not h:
                continue
            for k,q in enumerate((a,b,c)):
                if q:
                    v = [0,0,0,q]
                    v[k] = h
                    atoms.add(primitive(v))
    return sorted(atoms)


def maximin(columns, denominators):
    """Solve a finite matrix game with one common denominator per column.

    P is the payoff matrix after adding a positive shift. Maximize
    sum(y) subject to P^T y <= 1 and y >= 0. Variable labels start with
    the row player. Bland's rule is used in both ratio tests. The dual
    slack costs give the column player. Return both strategies as integers.
    """
    n = len(columns)
    require(n and len(denominators) == n and all(d > 0 for d in denominators), "columns")
    m = len(columns[0])
    require(m and all(len(c) == m for c in columns), "row count")
    shift = 1-min(min(c)//d for c,d in zip(columns, denominators))
    table = [[q+shift*d for q in c]+[d] for c,d in zip(columns, denominators)]
    table.append([-1]*m+[0])
    basis = list(range(m, m+n))
    free = list(range(m))
    scale = 1
    count = 0
    while True:
        objective = table[-1]
        col = min((j for j in range(m) if objective[j] < 0), key=free.__getitem__, default=None)
        if col is None:
            break
        leave = None
        for i in range(n):
            a = table[i][col]
            if a <= 0:
                continue
            if leave is None:
                leave = i
            else:
                delta = table[i][-1]*table[leave][col]-table[leave][-1]*a
                if delta < 0 or (not delta and basis[i] < basis[leave]):
                    leave = i
        require(leave is not None, "unbounded positive matrix game")
        pivot = table[leave]
        p = pivot[col]
        for i,row in enumerate(table):
            if i == leave:
                continue
            f = row[col]
            # Fraction-free pivot. The denominator is the old basis determinant.
            t = [(p*x-f*y)//scale for x,y in zip(row,pivot)]
            t[col] = -f
            table[i] = t
        pivot[col] = scale
        scale = p
        free[col], basis[leave] = basis[leave], free[col]
        count += 1
    norm = table[-1][-1]
    require(norm > 0, "invalid game value")
    primal = [0]*m
    for i,b in enumerate(basis):
        if b < m:
            primal[b] = table[i][-1]
    dual = [0]*n
    for j,b in enumerate(free):
        if b >= m:
            dual[b-m] = table[-1][j]*denominators[b-m]
    require(sum(primal)==sum(dual)==norm and min(primal)>=0 and min(dual)>=0, "game mass")
    price = F(scale,norm)-shift
    y = primitive(primal)
    w = primitive(dual)
    # Verify the two finite-game inequalities against the original columns.
    bound = price*sum(y)
    require(all(sum(a*b for a,b in zip(y,c))*bound.denominator <= bound.numerator*d
                for c,d in zip(columns,denominators)), "invalid upper strategy")
    support = [(j,F(h,denominators[j])) for j,h in enumerate(w) if h]
    require(all(sum(columns[j][i]*v for j,v in support) >= price*sum(w) for i in range(m)),
            "invalid lower strategy")
    return price, y, w, count


def realize(rows, atoms, weights, *, positive=True):
    """Turn a strict compact strategy into a finite law, preserving every strict sign."""
    active = [(z, F(w,sum(z))) for z,w in zip(atoms,weights,strict=True) if w]
    require(active and all(sum(w*row.at(z) for z,w in active)>0 for row in rows),
            "a strictly positive compact strategy is required")
    scale = 1
    while True:
        points, probabilities = [], []
        for z,a in active:
            p = tuple(max(int(positive), v*scale) for v in z[:3]) + (max(1,z[3]*scale),)
            points.append(primitive(p))
            probabilities.append(a*p[3])
        policy = list(zip(integer_mass(probabilities),points))
        if all(m.expected(policy) > 0 for m in rows):
            return policy, scale
        scale *= 2


def fit(rows, supplied=()):
    """Return a strictly fitting law or an exact nonpositive upper strategy.

    Equality at zero may be compatible with a nearest-integer tie. The
    boundary result alone does not prove infeasibility for the deployed rule.
    """
    require(rows, "no decisions")
    atoms = sorted(set(initial(rows)) | set(supplied))
    require(all(len(v)==4 and all(type(q) is int and q>=0 for q in v) and sum(v)>0
                for v in atoms), "invalid initial point")
    n = len(atoms)
    columns = [tuple(m.at(z) for m in rows) for z in atoms]
    steps = []
    while True:
        margin, y, w, pivots = maximin(columns, list(map(sum,atoms)))
        record = dict(value=str(margin/SCALE), pivots=pivots, actions=list(y),
                      mixture=[[n,list(z)] for z,n in zip(atoms,w) if n])
        steps.append(record)
        if margin > 0:
            answer, scale = realize(rows, atoms, w)
            return dict(status="fit",initial=n,steps=steps,law=answer,scale=scale,
                        margin=str(min(m.expected(answer) for m in rows)))
        combined = weighted(rows, y)
        require(all(combined.at(v)<=0 for v in DIRECTIONS),"uncontrolled recession ray")
        v = max(vertices([combined],negative=True), key=lambda v:F(combined.at(v),sum(v)))
        top = F(combined.at(v),sum(v))
        record["witness"] = v
        if top <= 0:
            # A zero at infinity cannot defeat a strict inequality
            # at every finite vertex when all recession slopes are nonpositive.
            strict = top < 0
            return dict(status="conflict" if strict else "boundary",initial=n,
                        steps=steps,multipliers=y)
        require(v not in atoms, "separating column already active")
        atoms.append(v)
        columns.append(tuple(m.at(v) for m in rows))


def finite_fit(rows, strict):
    """Exact sign feasibility, including weak inequalities and unbounded atoms.

    The proof in docs/remaining.md explains the activation constraints.
    This reference formulation enumerates the complete hinge arrangement.
    Use fit first on larger examples. A strict fit or a strict exclusion
    there already answers every choice of the tie flags.
    """
    from math import factorial
    m = len(rows)
    require(m and len(strict)==m and all(type(v) is bool for v in strict), "tie flags")
    points = list(vertices(rows))
    atoms = points+list(DIRECTIONS)
    r = m+4
    values = [tuple(f.at(z) for f in rows) for z in atoms]
    height = max(1,max(abs(a) for line in values for a in line))
    bound = factorial(r)*height**r
    mass_limit = r*bound
    terms = {t[:4] for f in rows for t in f.terms}

    def eligible(z, j):
        x,y,u,d = z
        return all(a*x+b*y+c*u>=h*d for a,b,c,h in terms if (a,b,c)[j]>0)

    columns = []
    for i,(v,payoffs) in enumerate(zip(atoms,values)):
        finite = i<len(points)
        col = [mass_limit*g-int(b) for g,b in zip(payoffs,strict)]
        col.append(mass_limit*int(finite)-1)
        for j in range(3):
            col.append(bound*int(eligible(v,j)) if finite else -int(i==len(points)+j))
        columns.append(col)
    val, dual, w, pivots = maximin(columns, [1]*len(columns))
    result = dict(vertices=len(points),height=height,bound=bound,pivots=pivots)
    if val < 0:
        return dict(result,status="infeasible",multipliers=dual,value=str(val))
    # Realize each direction from a vertex with positive mass at which
    # moving in this direction leaves every relevant hinge active.
    active = {i:[p*x for x in v] for i,(v,p) in enumerate(zip(points,w)) if p}
    for j,h in enumerate(w[len(points):]):
        if h:
            i = next(i for i in active if eligible(points[i],j))
            active[i][j] += h
    masses = primitive([v[-1] for v in active.values()])
    law = [(p,primitive(v)) for p,v in zip(masses,active.values())]
    gaps = [row.expected(law) for row in rows]
    require(all(g>0 or (g==0 and not b) for g,b in zip(gaps,strict)),"invalid finite law")
    return dict(result,status="fit",law=law,margins=list(map(str,gaps)))
