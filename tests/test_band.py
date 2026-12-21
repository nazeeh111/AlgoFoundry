"""Test two central-row enclosures against expanded small filters."""
from copy import deepcopy
from fractions import Fraction as F
from math import comb
from unittest import TestCase

from algofoundry import band,missing
from verification.band import PI,Check,weights,verify
from verification.window import integer_bounds,early_triples,read
from pathlib import Path


class BandTest(TestCase):
    def test_probabilities(self):
        x=F("3.14159265358979323846264338327950288419716939937510")
        self.assertTrue(x<PI[0]<PI[1]<x+F(1,10**50))
        for n in (100,101,205,258,511,804,1117):
            D=1<<110
            low,high=band.central(n,D)
            self.assertLessEqual(low<<n,D*comb(n,n//2))
            self.assertLessEqual(D*comb(n,n//2),high<<n)
            for i,l,u in weights(n,D):
                self.assertLessEqual(l<<n,comb(n,i)*D)
                self.assertLessEqual(comb(n,i)*D,u<<n)
        integer_bounds()

    def test_integer_and_real(self):
        for n in (100,101,131,160,259,516,775,1537):
            approx=band.Profile(n)
            result=approx.search()
            alternative=Check(n)
            other=alternative.prove(result)
            exact,_=missing.Profile(n).solve()
            self.assertEqual(other["bits"],exact["bits"])
            v,w=result["integer"]
            C=1<<result["bits"]
            observed=missing.expand(n,C,v,w)
            J=F((sum(map(abs,observed))+C)*n*(n-4),C*(1<<n))
            self.assertLessEqual(approx.price(v,w,C,False),J)
            self.assertLessEqual(J,approx.price(v,w,C,True))
            a=F(n*(n-4)*(C+(n-3)*v-w),4*C)
            t=alternative.T(v,C)
            self.assertLessEqual(alternative.bound(a,t,False),J)
            self.assertLessEqual(J,alternative.bound(a,t,True))
            lo,hi=alternative.real(result)
            x,y=map(F,exact["real"])
            raw=missing.expand(n,1,x,y)
            real=F((sum(map(abs,raw))+1)*n*(n-4),1<<n)
            self.assertLessEqual(lo,real)
            self.assertLessEqual(real,hi)

    def test_summary_substitution(self):
        root=Path("results")
        summary=read(root/"missing-verified.json")["widths"]
        actual=early_triples(root,summary)
        self.assertEqual([actual[i] for i in (774,775,776)],[22,18,22])
        for n in ("774","776"):
            with self.assertRaisesRegex(ValueError,"changed early triple"):
                early_triples(root,{**summary,n:{"bits":25}})

    def test_counterfeits(self):
        doc=band.design(1537)
        self.assertEqual(doc["bits"],20)
        fake=deepcopy(doc)
        fake["bits"]+=1
        fake["integer"]=[2*x for x in fake["integer"]]
        with self.assertRaisesRegex(ValueError,"previous gain"):
            verify(fake)
        for field,index in (("real",0),("integer",1)):
            other=deepcopy(doc)
            other[field][index]=42
            with self.assertRaises(ValueError):
                verify(other)
        with self.assertRaises(ValueError):
            band.design(3)
