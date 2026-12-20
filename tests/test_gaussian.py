"""Adversarial checks for the Hermite and rational quadrature steps."""
from fractions import Fraction as F
from math import comb,factorial
from pathlib import Path
import json
import unittest
from verification.gaussian import hermite,head,total_even,certificate,monic


def explicit(j,x):
    return sum(F((-1)**l*factorial(j),factorial(j-2*l)*factorial(l)*2**l)*x**(j-2*l)
               for l in range(j//2+1))


class GaussianTest(unittest.TestCase):
    def test_first_odd_orders(self):
        self.assertEqual(hermite(2,0),-1)
        self.assertEqual(hermite(3,1),-2)
        for j in range(11):
            for x in map(F,("-1.25","0","1","5/2","3.982")):
                self.assertEqual(hermite(j,x),explicit(j,x))

    def test_quadrature(self):
        # Reference constants rounded down at 18 decimal places.
        for interval,decimal in [(head(F(1))[0],"0.606530659712633423"),
                                  (head(F(1))[1],"0.855624391892148803"),
                                  (total_even(),"1.253314137315500251")]:
            lo,hi=interval
            self.assertTrue(F(decimal)<lo<=hi<F(decimal)+F(1,10**18))

    def test_gap_and_monic_identity(self):
        record=json.loads(Path("results/gaussian-witnesses.json").read_bytes())
        for order,points in record.items():
            s=int(order)
            low,high=certificate(s,points)
            self.assertGreater(low,high*F(104,100))
            roots=list(map(F,points[1]))
            coeffs=monic(s,roots)
            for x in roots:
                self.assertEqual(sum(b*explicit(j,x) for j,b in enumerate(coeffs)),0)
        with self.assertRaises(ValueError):
            certificate(3,[["0.1"],["1.95"]])
        with self.assertRaises(ValueError):
            certificate(4,[["1","1"],["1","2"]])

    def test_normalized_integer_coordinates(self):
        for s in range(2,8):
            for n in (s+1,s+4,s+7):
                k=n-s
                u=[-3+j%5 for j in range(s)]
                c=sum(a*2**i for i,a in enumerate(u))
                u.append(5)
                c+=5*2**s
                q=[sum(t*comb(j,i) for j,t in enumerate(u)) for i in range(s+1)]
                weights=[sum(a*(-1)**(i-j)*comb(k,i-j) for j,a in enumerate(q) if j<=i)
                         for i in range(n+1)]
                b=[sum(2**i*comb(s-i,j-i)*u[i] for i in range(j+1)) for j in range(s+1)]
                self.assertEqual(b[-1],c)
                for i,v in enumerate(weights):
                    r=0
                    for j,w in enumerate(b):
                        z=sum((-1)**a*comb(i,a)*comb(n-i,j-a) for a in range(j+1))
                        r+=w*F(z,comb(n,j))
                    self.assertEqual(v*2**s,(-1)**i*comb(n,i)*r)


if __name__=="__main__":
    unittest.main()
