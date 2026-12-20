"""A weighted tree program. No access to a teacher, examples or task labels.

Vectors describe a rooted input. Joining vectors identifies their roots.
The two edge maps mean adding an ordinary or a marked parent, respectively.
The coefficient of a formal perturbation gives a product with the entire
off-diagonal matrix of two-mark responses in two sweeps of the tree.
"""
from dataclasses import dataclass
from fractions import Fraction
import json
from pathlib import Path


def require(cond,reason):
    if not cond:
        raise ValueError(reason)


def number(x):
    if type(x) is int:
        return x
    if type(x) is str:
        x=Fraction(x)
    if type(x) is not Fraction:
        raise ValueError("exact rational scalars required")
    return x.numerator if x.denominator==1 else x


def encode(values):
    if isinstance(values,(list,tuple)):
        return list(map(encode,values))
    v=number(values)
    return v if type(v) is int else str(v)


def decode(values,shape):
    if not shape:
        return number(values)
    require(isinstance(values,(tuple,list)) and len(values)==shape[0],"tensor shape")
    return tuple(decode(v,shape[1:]) for v in values)


def dot(x,y):
    return sum(a*b for a,b in zip(x,y,strict=True))


def mv(matrix,x):
    return tuple(dot(row,x) for row in matrix)


def add(x,y):
    return tuple(a+b for a,b in zip(x,y,strict=True))


def scale(a,x):
    return tuple(a*b for b in x)


def structure(parent):
    """Topological vertex numbering. A root may occur at any index."""
    children=[[] for _ in parent]
    roots=[]
    for v,u in enumerate(parent):
        require(type(u) is int and -1<=u<v,"invalid parent")
        (roots if u<0 else children[u]).append(v)
    return children,roots


@dataclass(frozen=True)
class Algebra:
    unit: tuple
    read: tuple
    gram: tuple
    product: tuple
    up: tuple
    mark: tuple

    @property
    def width(self):
        """Stored coordinate count. The target function may have a different rank."""
        return len(self.unit)

    def forward(self,a,b):
        return tuple(dot(a,mv(m,b)) for m in self.product)

    def payload(self):
        # "rank" in format 1 denotes the chosen factorization width.
        return {"format":"af-glue-1","rank":self.width,
                **{field:encode(getattr(self,field)) for field in self.__dataclass_fields__}}

    @classmethod
    def from_payload(cls,obj):
        r=obj.get("rank")
        require(obj.get("format")=="af-glue-1" and type(r) is int and 1<=r<=32,
                "unknown program format or unsupported dimension")
        return cls(*(decode(obj[field],(r,)*k) for field,k in zip(
            cls.__dataclass_fields__,(1,1,2,3,2,2),strict=True)))

    @classmethod
    def load(cls,path):
        return cls.from_payload(json.loads(Path(path).read_bytes()))

    def response(self,parent,marked=()):
        """Return the alternating sum over deletions of the marked child IDs."""
        children,roots=structure(parent)
        ids=list(marked)
        require(all(type(u) is int and 0<=u<len(parent) and parent[u]>=0 for u in ids),
                "marks must be nonroot vertices")
        selected=set(ids)
        out=[None]*len(parent)
        counts=[0]*len(parent)
        for v in range(len(parent)-1,-1,-1):
            state=self.unit
            for w in children[v]:
                state=self.forward(state,mv(self.mark if w in selected else self.up,out[w]))
                counts[v]+=counts[w]+int(w in selected)
            out[v]=state
        # Alternating sums vanish when the chosen variables span components.
        return sum(dot(self.read,out[v]) for v in roots if counts[v]==len(selected))

    def rows(self,parent,weights=None):
        """All one-edge effects and the matrix-vector product for distinct pairs.

        The endpoint of each edge is its child. The caller supplies an n-vector
        with zeros at the roots or omits it for unit weights on every edge.
        """
        child,roots=structure(parent)
        n=len(parent)
        if weights is None:
            weights=[int(p>=0) for p in parent]
        require(len(weights)==n,"expected one weight per vertex")
        w=[number(v) for v in weights]
        require(all(w[v]==0 for v in roots),"a root has no edge to weight")
        one=(self.unit,(0,)*self.width)

        def join(a,b):
            x,dx=a
            y,dy=b
            return (self.forward(x,y),add(self.forward(x,dy),self.forward(dx,y)))

        def extend(v,state):
            x,dx=state
            return (mv(self.up,x),add(mv(self.up,dx),scale(w[v],mv(self.mark,x))))

        inside=[None]*n
        down=[None]*n
        incoming=[one]*n
        single=[0]*n
        pair=[0]*n
        for u in range(n-1,-1,-1):
            state=one
            for v in child[u]:
                state=join(state,down[v])
            inside[u]=state
            if parent[u]>=0:
                down[u]=extend(u,state)
        for u,neighbors in enumerate(child):
            if not neighbors:
                continue
            prefix=[incoming[u]]
            for v in neighbors[:-1]:
                prefix.append(join(prefix[-1],down[v]))
            tail=one
            for i in range(len(neighbors)-1,-1,-1):
                v=neighbors[i]
                outside=prefix[i] if i==len(neighbors)-1 else join(prefix[i],tail)
                a,da=outside
                x,dx=inside[v]
                across=mv(self.gram,mv(self.mark,x))
                single[v]=dot(a,across)
                pair[v]=dot(da,across)+dot(a,mv(self.gram,mv(self.mark,dx)))
                incoming[v]=extend(v,outside)
                if i:
                    tail=down[v] if i==len(neighbors)-1 else join(tail,down[v])
        return single,pair


def histogram(single,pair,parent):
    """For a matching score, derive the entire pair table from unit-weight rows."""
    require(len(single)==len(pair)==len(parent),"missing rows")
    m=sum(u>=0 for u in parent)
    b=sum(single)
    require(all(a in (0,1) and (v>=0 if a else v<=0) for a,v in zip(single,pair)),
            "outside the sign conditions")
    n=sum(-v for v in pair if v<0)
    p=sum(v for v in pair if v>0)
    require(n%2==p%2==0,"nonintegral count")
    counts={"000":(m-b)*(m-b-1)//2-n//2,"001":n//2,"011":b*(m-b),
            "111":p//2,"112":b*(b-1)//2-p//2}
    require(min(counts.values())>=0,"invalid combination of counts")
    return counts
