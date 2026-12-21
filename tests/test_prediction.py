"""Tiny implementation fixtures. All substantive transfer grids remain separate."""
from copy import deepcopy
from dataclasses import replace
from fractions import Fraction as F
from itertools import combinations,product
from unittest import TestCase
from algofoundry.prediction import Prediction,simplex,boundary
from algofoundry.response_solver import real,threshold
from algofoundry.rounding import frame
from algofoundry.adjacent import chain
from algofoundry.adjacent_signals import Sensors
from verification.prediction import verify
from verification.round_obstruction import linear


def fixtures():
    for k in (1,2):
        for s in (1,2,3):
            for lag in (1,2):
                extra=[]
                for _ in range(s):
                    avail=boundary(simplex(k)+tuple(extra))
                    extra.append(avail[(k+len(extra))%len(avail)])
                yield Prediction("surface",k,s,lag,extras=tuple(extra))
                for p in (2,3):
                    yield Prediction("cycle",k,s,lag,p,k-1)
                    yield Prediction("cycle",k,s,lag,p,k)


class PredictionTests(TestCase):
    def test_exact(self):
        positive=nodes=zeros=0
        for spec in fixtures():
            for v in (spec,replace(spec,noise=tuple(1+(3*i)%5 for i in range(spec.n+1)))):
                opt,b=real(v)
                solution=threshold(opt,b)
                self.assertEqual(solution["status"],"success")
                doc=solution["proof"]
                nodes+=verify(doc)
                positive+=doc["bits"]>0
                zeros+=opt.row.count(0)>v.size
                if v.size>=2:
                    C=1<<doc["bits"]
                    schedule=chain(frame(opt),C)
                    signals=Sensors.make(opt,C,schedule)
                    self.assertEqual(signals.root.shape,(v.n+1,))
        self.assertGreater(min(positive,zeros,nodes),0)

    def test_brute(self):
        for spec in fixtures():
            if spec.size>2 or spec.degree!=1:
                continue
            opt,b=real(spec)
            # Independently enumerate all real vertices in the two free
            # coordinates, including degenerate intersections.
            costs=[]
            for J in combinations(range(spec.n+1),spec.size):
                A=[[col[i] for col in spec.columns] for i in J]
                try:
                    u=linear(A,[-spec.base[i] for i in J])
                except StopIteration:
                    continue
                costs.append(spec.norm(spec.construct(u,1)))
            self.assertEqual(opt.real,min(costs))
            a=threshold(opt,b)["proof"]["bits"]
            # The last readings of a feasible numerator are bounded by
            # its total norm. Enumerate that entire box for small budgets.
            for depth in range(a+1):
                C=1<<depth
                B=int(C*opt.limit)
                if B>60:
                    continue
                good=False
                for tail in product(range(-B,B+1),repeat=spec.size):
                    u=spec.coordinates([0]*spec.rank+list(tail),C)
                    if spec.norm(spec.construct(u,C))<=B:
                        good=True
                        break
                self.assertEqual(good,depth>=a)

    def test_forgery_and_cap(self):
        spec=Prediction("cycle",2,3,2,3,1)
        o,f=real(spec)
        doc=threshold(o,f)["proof"]
        self.assertGreater(verify(doc),0)
        for path in (("tree",2,1),("x",0),("inactive",0),("dual",1),("spec","lag")):
            bad=deepcopy(doc)
            if path[0]=="x":
                bad["x"]=list(bad["x"])
            z=bad
            for i in path[:-1]:
                z=z[i]
            z[path[-1]]=10**7
            with self.assertRaises(ValueError):
                verify(bad)
        limited=threshold(o,f,max_subproblems=0)
        self.assertIsNone(limited["proof"])
        self.assertEqual(limited["status"],"cap")
