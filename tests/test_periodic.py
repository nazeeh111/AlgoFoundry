"""The finite fold, lift, coefficients and the analytic compactness controls."""
import unittest
from math import comb,factorial
from itertools import product
from algofoundry.periodic import (averaged,peak_moments,coefficients,fold,generate,least,
                                 lift,lower_three,norm,signed_lifts,slopes,
                                 times_step,verify_lifts)


class PeriodicTest(unittest.TestCase):
    def test_product_recurrence(self):
        for a,b,c in product(range(4),repeat=3):
            steps={i:n for i,n in enumerate((a,b,c),1) if n}
            x=[1]
            for i,n in steps.items():
                for _ in range(n):
                    x=times_step(x,i)
            self.assertEqual(coefficients(steps),x)

    def test_finite_profiles(self):
        for p in (2,3,5,7):
            for d in range(1,p):
                y=least(p,d)
                self.assertGreaterEqual(norm(y),2*d)
                x=lift(y,d)
                self.assertEqual(fold(x,p),y)
                self.assertFalse(any(sum(v*comb(i,j) for i,v in enumerate(x)) for j in range(d)))
                self.assertTrue(sum(v*comb(i,d) for i,v in enumerate(x))%p)

    def test_exact_outputs(self):
        for p in (2,3,5,7):
            for k in range(1,20):
                info=generate(p,k)
                x=info["coefficients"]
                self.assertEqual([sum(a*i**j for i,a in enumerate(x)) for j in range(k)],[0]*k)
                self.assertEqual(sum(a*i**k for i,a in enumerate(x)),
                                 (-1)**k*factorial(k)*info["gain"])
                self.assertEqual(norm(fold(x,p)),info["lower"])
                if p==3:
                    self.assertEqual(info["lower"],lower_three(k))

    def test_signed_and_averaged(self):
        for p in (3,5,7,11,13,17,19,23,29,31):
            whole=verify_lifts(signed_lifts(p),p)
            self.assertEqual(peak_moments(p,whole)["peak_moments"][0],p**2)
            self.assertEqual(peak_moments(p,averaged(p))["peak_moments"][0],p**3)
        with self.assertRaises(ValueError):
            verify_lifts(signed_lifts(7),7,compact=True)
        with self.assertRaises(ValueError):
            verify_lifts(slopes(11,[0]*11),11,compact=True)

    def test_full_blocks(self):
        for seed,period,rows in (([1]*16+[2]*10+[4],27,None),
                                 ([1]*5+[2]*2+[4,5],9,signed_lifts(3)),
                                 ([1,1,2],3,[[0,1,2]])):
            for m,b in ((1,0),(1,1),(2,2)):
                k=1+2*(m*period+b)
                steps=[1]+[1,2]*b+seed*(2*m)
                expected=[1]
                gain=1
                for s in steps:
                    out=[0]*(len(expected)+s)
                    for i,c in enumerate(expected):
                        out[i]+=c
                        out[i+s]-=c
                    expected=out
                    gain*=s
                info=generate(3,k,rows)
                self.assertEqual(expected,info["coefficients"])
                self.assertEqual(gain,info["gain"])
                self.assertEqual(norm(fold(expected,3)),lower_three(k))
                self.assertEqual(len(steps),k)
                self.assertEqual(sum(c*comb(i,k) for i,c in enumerate(expected)),-gain)

    def test_no_uniformity_and_local_trap(self):
        self.assertEqual(peak_moments(3,{1:5,5:1})["peak_moments"],[6,0,30])
        x=coefficients({1:5,5:1})
        self.assertEqual(sum(c*(-1)**i for i,c in enumerate(x)),64)
        self.assertEqual(verify_lifts([[0,1,2]],3),{1:2,2:1})
        for m in range(1,5):
            step=12*m+1
            rows=[[0,1,2],[0,step,2*step]]
            info=generate(3,12*m+1,rows)
            self.assertGreaterEqual(3*info["norm"],4*info["lower"])

    def test_short_dyadic(self):
        for m in range(1,20):
            k,a=6*m,2*m
            x=coefficients({1:k-a,2:a})
            self.assertEqual(norm(fold(x,3)),lower_three(k))
            self.assertGreaterEqual(norm(x),lower_three(k))
            self.assertLess(norm(x),1.02*lower_three(k))


if __name__=="__main__":
    unittest.main()
