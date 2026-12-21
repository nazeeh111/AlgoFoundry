"""Test compact decisions, finite certificates and independent inequalities."""
from copy import deepcopy
from fractions import Fraction as F
from math import comb
from unittest import TestCase

from algofoundry.wide import analyze,design,bisect,constants
from algofoundry.wide_finite import sequence
from verification.wide_finite import verify as verify_finite
from verification.wide import verify,enclosure


class WideTests(TestCase):
    def test_finite_coordinate_identity(self):
        for n in (5,7,8,15,30):
            h=n-4
            for v,w,C in ((1,0,1),(-3,4,7),(-1024,230,8192)):
                alpha=F(h*n*(C+(n-3)*v-w),4*C)
                T=F(h*n*(C+h*v),2*C)
                d=(n+alpha-F(n-2,h)*T)/(n-1)
                for i in range(n+1):
                    z=n-2*i
                    val=alpha+(T-2*alpha)*z/n+d*F(z*z-n,n)
                    j=lambda k:comb(n-2,k) if k>=0 else 0
                    signed=v*j(i)-(C+(n-2)*v)*j(i-1)+w*j(i-2)
                    self.assertEqual(val,F(-n*h*signed,C*comb(n,i)))

    def test_independent_suggestions(self):
        bounds=constants(12)[1]
        alt=enclosure(bisect(12))
        for i in (0,2):
            self.assertLess(max(bounds[i],alt[i]),min(bounds[i+1],alt[i+1]))
        self.assertTrue(bounds[0]<F("0.200076084670672923")<bounds[1])

    def test_depth(self):
        self.assertIsNone(design(100)["upper"])
        with self.assertRaises(ValueError):
            analyze(2)
        for k in (13,17,60,128):
            self.assertEqual(design((1<<k)+4)["minimum"],2*k-1)
        for k in (16,17,30,61,98):
            self.assertEqual(design(3*(1<<k)+4)["minimum"],(5*k+1)//2+4)
        self.assertEqual(design(10**12)["minimum"],98)
        self.assertIsNone(design(10**6)["minimum"])

    def test_forged(self):
        old=design(10**12)
        for path in (("integer",0),("integer",1),("upper",),("proof","critical"),
                     ("proof","radii",0),("proof","radii",1),("proof","radii",2)):
            altered=deepcopy(old)
            obj=altered
            for k in path[:-1]:
                obj=obj[k]
            obj[path[-1]]+=42
            with self.assertRaises(ValueError):
                verify(altered)
        abstention=design(10**6)
        abstention["minimum"]=abstention["upper"]
        with self.assertRaises(ValueError):
            verify(abstention)

    def test_bridge(self):
        example=sequence(12)
        self.assertEqual(verify_finite(example)["bits"],34)
        for path in (("integer",0),("real",1,"index"),("cuts",1),("bits",)):
            altered=deepcopy(example)
            obj=altered
            for k in path[:-1]:
                obj=obj[k]
            obj[path[-1]]+=5
            with self.assertRaises(ValueError):
                verify_finite(altered)
