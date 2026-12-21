"""Moment, exchange and exact inner bound checks on small grids."""
from fractions import Fraction as F
from itertools import combinations
from math import prod
import unittest
from algofoundry.round_space import Request,rays,exchange


def inputs():
    for k in range(1,4):
        for s in range(1,5):
            families=[("derivative",0),("forecast",0),("block",0),("change",1),("change",3)]
            families.extend(("missing",i) for i in range(1,s+1))
            for tag,lag in families:
                yield Request(tag,k,s,lag)
                yield Request(tag,k,s,lag,tuple(1+(7*i+5*k)%9 for i in range(k+s+1)),"1/25")


def cardinal(spec,sites):
    total=0
    for j in sites:
        q=[1]
        for i in sites:
            if i==j:
                continue
            q=[u-spec.sites[i]*v for u,v in zip([0]+q,q+[0])]
        n=sum(a*b for a,b in zip(q,spec.powers))
        d=prod(spec.sites[j]-spec.sites[i] for i in sites if j!=i)
        total+=spec.weights[j]*abs(F(n,d))
    return total


class TestGeometry(unittest.TestCase):
    def test_exact_dual_and_optimum(self):
        for spec in inputs():
            o=exchange(spec)
            d=o.denominator
            self.assertEqual(o.real,min(cardinal(spec,b) for b in
                         combinations(range(spec.n+1),spec.k+1)),spec)
            self.assertEqual(spec.test(o.row,d),o.real*d)
            self.assertEqual(spec.construct(o.coords,d),o.row)
            self.assertTrue(all(abs(b)<=w*d for b,w in zip(o.dual,spec.weights)))
            for i,v in o.directions:
                self.assertEqual(sum(a*b for a,b in zip(v,o.dual)),0)
                self.assertEqual(v[i],d)
            for i,lo,hi,v in rays(o):
                for t in (lo,hi):
                    y=[a+t*b for a,b in zip(o.coords,v)]
                    self.assertEqual(spec.norm(spec.construct(y,d)),d*o.limit)
                    farther=[a+2*t*b for a,b in zip(o.coords,v)]
                    self.assertGreater(spec.norm(spec.construct(farther,d)),d*o.limit)

    def test_integral_coordinates(self):
        for p in inputs():
            for C in (1,2,512):
                coords=[(4*j-1)*(-1)**j for j in range(p.size)]
                x=p.construct(coords,C)
                self.assertEqual(p.coordinates(x,C),tuple(coords))
                p.test(x,C)
            # Any exact difference polynomial with integral quotient,
            # including the elementary missing-site columns, must lift.
            for i in range(p.size+int(p.family=="missing")):
                if p.family=="missing" and i==p.lag:
                    continue
                x=[0]*(p.n+1+int(p.family=="missing"))
                for j,v in enumerate(p.difference):
                    x[i+j]=v
                if p.family=="missing":
                    q=x[p.lag]
                    for j,v in enumerate(p.difference):
                        x[p.lag+j]-=v*q
                    self.assertEqual(x.pop(p.lag),0)
                z=p.coordinates(x,0)
                self.assertTrue(all(type(i) is int for i in z))
                self.assertEqual(p.construct(z,0),tuple(x))

    def test_unrepresentable_or_invalid_query(self):
        for args in (("missing",2,1,2),("change",2,2,0),("block",2,2,1),("foo",2,2,1)):
            with self.assertRaises(ValueError):
                Request(*args)


if __name__=="__main__":
    unittest.main()
