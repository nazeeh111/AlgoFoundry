"""A least-order distinguishing experiment between explicit weighted programs.

Expressions are stored as a dependency DAG. There is no bound on the order
of the expanded expression. The rank and cost tests use rational arithmetic.
"""
from dataclasses import dataclass
from heapq import heappush,heappop
from math import gcd,lcm
import argparse
import json
from pathlib import Path
from .interaction import Algebra,require,encode,dot,mv


class Span:
    """Online row echelon form. Accepted program states stay in their original basis."""
    def __init__(self):
        self.reducers=[]

    def add(self,vector):
        """Fraction-free elimination. Scale only the rank test, never the state."""
        if all(type(x) is int for x in vector):
            v=list(vector)
        else:
            d=lcm(*(x.denominator for x in vector))
            v=[int(x*d) for x in vector]
        for pivot,scale,row in self.reducers:
            a=v[pivot]
            if not a:
                continue
            if scale!=1:
                g=gcd(a,scale)
                if g!=scale:
                    v=[x*(scale//g) for x in v]
                a//=g
            for i,x in row:
                v[i]-=a*x
        for j,x in enumerate(v):
            if x:
                z=gcd(*v)*(1 if x>0 else -1)
                self.reducers.append((j,x//z,[(i,s//z) for i,s in enumerate(v) if s]))
                return True
        return False


def audit(model):
    """Search assumes a commutative unital algebra, with a root-invariant lift.

    The marked extension is not used by ordinary distinguishing search.
    Some negative-control models are evaluable numerically but need not
    describe a statistic of unrooted trees. Reject them here.
    """
    n=model.width
    e=model.unit
    basis=[tuple(int(i==j) for j in range(n)) for i in range(n)]
    # Multiplication matrices for basis elements, stored as columns.
    cols=[[tuple(m[i][j] for m in model.product) for j in range(n)] for i in range(n)]
    for i,x in enumerate(basis):
        require(model.forward(e,x)==x==model.forward(x,e),"invalid algebra unit")
        for j,y in enumerate(basis):
            require(cols[i][j]==cols[j][i],"noncommutative gluing")
            require(dot(model.read,cols[i][j])==model.gram[i][j],"incorrect scalar pairing")
            require(dot(model.gram[i],mv(model.up,y))==dot(model.gram[j],mv(model.up,x)),
                    "root-dependent ordinary extension")
            # Associativity equals commutation of all multiplication
            # matrices when the product is already commutative.
            if i>=j:
                continue
            for k in range(n):
                for r in range(n):
                    require(dot(model.product[r][i],cols[j][k])==dot(model.product[r][j],cols[i][k]),
                            "nonassociative gluing")


@dataclass(frozen=True)
class Program:
    unit: tuple
    lift: object
    join: object
    observe: object

    @classmethod
    def of(cls,model):
        audit(model)
        return cls(model.unit,lambda x:mv(model.up,x),model.forward,lambda x:dot(model.read,x))


def separate(first,second):
    """Return a smallest tree or a certificate of linear span closure.

    Only independent states enter the queue of operands. Raising a new
    parent costs one edge. Gluing two roots costs the sum of operand costs.
    Neither action is selected by a teacher.
    """
    programs=(first,second)
    candidates=[(0,())]
    nodes=[]
    vectors=[]
    seen=Span()
    tested=0
    while candidates:
        size,args=heappop(candidates)
        tested+=1
        states=[]
        values=[]
        for h,p in enumerate(programs):
            x=(p.unit if not args else p.lift(vectors[args[0]][h]) if len(args)==1
               else p.join(vectors[args[0]][h],vectors[args[1]][h]))
            states.append(x)
            values.append(p.observe(x))
        if not seen.add(states[0]+states[1]):
            require(values[0]==values[1],"nonlinear readout")
            continue
        k=len(nodes)
        nodes.append(dict(edges=size,operands=list(args)))
        vectors.append(states)
        if values[0]!=values[1]:
            return dict(different=True,order=size+1,values=encode(values),nodes=nodes,tested=tested)
        heappush(candidates,(size+1,(k,)))
        for i in range(1,k+1):  # index 0 is the unit and need not be glued
            heappush(candidates,(nodes[i]["edges"]+size,(i,k)))
    return dict(different=False,nodes=nodes,tested=tested)


def expand(report,limit=10000):
    require(report["different"] and report["order"]<=limit,"no witness within expansion limit")
    nodes=report["nodes"]
    stack=[(len(nodes)-1,0)]
    p=[-1]
    while stack:
        j,u=stack.pop()
        operands=nodes[j]["operands"]
        require(len(operands)<=2 and all(0<=i<j for i in operands),"invalid DAG")
        if len(operands)==1:
            stack.append((operands[0],len(p)))
            p.append(u)
            require(len(p)<=limit,"expanded size exceeds bound")
        else:
            for arg in operands:
                stack.append((arg,u))
    require(len(p)==report["order"],"incorrect expanded size")
    return p


if __name__=="__main__":
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument("left",type=Path)
    arg.add_argument("right",type=Path)
    arg.add_argument("--expand",type=int,default=0)
    a=arg.parse_args()
    rpt=separate(*[Program.of(Algebra.load(x)) for x in (a.left,a.right)])
    if rpt["different"] and a.expand:
        rpt["parent"]=expand(rpt,a.expand)
    print(json.dumps(rpt,indent=2))
