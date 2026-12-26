"""Cross-check the price-invariance calculation including ties to even."""
from fractions import Fraction as F
from random import Random
from unittest import TestCase
from verification.price_invariance import nearest,worst


class PriceTests(TestCase):
    def test_half_even(self):
        for u in range(1,30):
            for n in range(-88,110):
                self.assertEqual(nearest(n,u),round(F(n,u)))

    def test_attaining_price(self):
        rng=Random(5302)
        for _ in range(96):
            side=rng.choice([-1,1])
            lo=rng.randrange(-2,28)
            hi=lo+rng.randrange(1,35)
            u=rng.randrange(1,250)
            a,b=[rng.randrange(-500,2000) for _ in (0,1)]
            v=worst(a,b,side,u,lo,hi)
            def gap(w,c):
                return round((F(w,u)+side*c)*10**6/max(1,c))
            self.assertEqual(v,min((gap(a,c)-gap(b,c),c) for c in range(lo,hi+1)))
