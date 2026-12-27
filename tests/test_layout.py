"""Exhaust mixed radix covers on non-dyadic inputs, with no search pruning."""
from itertools import product
from math import prod
from unittest import TestCase
from algofoundry.rice_layout import solve


class LayoutTests(TestCase):
    def test_rectangle_footprints(self):
        for n,w,b in [(5,(1,1,2),6),(6,(1,2,3),6),(9,(2,2,3,5),7),
                      (8,(1,3,4),7),(11,(1,2,5,6),10)]:
            m=len(w)
            vectors=[x for x in product(*(range(n//y+1) for y in w))
                     if sum(x[i]*w[i] for i in range(m))<=n]
            actual={}
            prices={}
            for r in product(*(range(n//y+2)[1:] for y in w)):
                coarse={tuple(x[i]//r[i] for i in range(m)) for x in vectors}
                if len(coarse)*prod(r)>1<<b:
                    continue
                actual[r]=len(coarse)
                span=[1+n//(r[i]*w[i]) for i in range(m)]
                prices[r]=8*len(coarse)+2*min(
                    sum(prod(s for j,s in enumerate(span) if (mask>>j)&1==k) for k in (0,1))
                    for mask in range(1,(1<<m)-1))
            d=solve(w,n,b)
            self.assertEqual(d["initial"],len(vectors))
            self.assertEqual(d["trials"]["complete"],len(actual))
            self.assertEqual({tuple(x) for x in d["winners"]},{k for k,v in actual.items() if v==min(actual.values())})
            self.assertEqual(d["minimum"],min(actual.values()))
            self.assertEqual(d["table_bytes"],min(prices.values()))
            self.assertEqual({tuple(row["radices"]) for row in d["designs"]},
                             {k for k,v in prices.items() if v==min(prices.values())})
            # In the power-of-two restriction the smallest radix
            # above the largest digit may exceed that digit plus one.
            domains=[tuple(1<<j for j in range((n//v).bit_length()+1)) for v in w]
            power=1<<b
            for r in product(*domains):
                h=len({tuple(x[i]//r[i] for i in range(m)) for x in vectors})
                if prod(r)*h<=1<<b:
                    power=min(power,h)
            self.assertEqual(d["powers"][-2]["entries"],power)
