"""Off-panel exact tests. Forecast and aggregation cases here have n <= 6."""
from fractions import Fraction as F
from itertools import combinations,product
from math import prod,comb,factorial
from pathlib import Path
import json
import unittest
from algofoundry.signal import Spec,geometry,exchange,materialize,check_signal
from algofoundry.slices import Run


class SignalTest(unittest.TestCase):
    def test_anchored_and_derivative(self):
        for n,k in ((4,1),(5,2),(6,3)):
            for future in ((),(1,),(2,),(1,2,2),(3,4,5)):
                for w in (tuple([1]*(n+1)),tuple(i+1 for i in range(n+1)),
                          tuple(1+6*(i%2) for i in range(n+1))):
                    spec=Spec(k,n,future,w)
                    costs={}
                    for B in combinations(range(n+1),k+1):
                        weights=[]
                        for i in B:
                            d=prod(i-j for j in B if j!=i)
                            a=sum(prod(-t-j for j in B if j!=i) for t in future)
                            weights.append(F(a if future else (-1)**k*factorial(k),d))
                        costs[B]=sum(abs(x)*w[i] for i,x in zip(B,weights))
                    data=geometry(spec)
                    self.assertEqual(min(costs.values()),data.real)
                    self.assertEqual(set(data.near),{b for b,x in costs.items() if x<=data.limit})
                    for row,_,_ in data.points:
                        c,v,x=row[0],row[1:n-k+1],row[n-k+1:]
                        check_signal(spec,x,c,data.limit)
                        self.assertEqual(materialize(spec,"center",v,c),list(x))
                    solution=Run(data,"span","middle").solve()["result"]
                    bits,x=solution["bits"],solution["x"]
                    for j in range(k+1):
                        target=sum((-t)**j for t in future) if future else (
                            (-1)**k*factorial(k) if j==k else 0)
                        self.assertEqual(sum(a*i**j for i,a in enumerate(x)),target*2**bits)
                    for rule in ("first","mrv","tail","corner"):
                        solver=Run(data,rule,"midpoint").solve()
                        self.assertEqual(solver["result"]["bits"],bits)

    def test_exact_off_panel_census(self):
        for spec in (Spec(2,4,(1,)),Spec(2,4,(1,2)),Spec(1,3,(2,)),Spec(2,4)):
            region=geometry(spec)
            result=Run(region,"mrv","middle").solve()["result"]
            for a in range(result["bits"]):
                gain=1<<a
                cap=int(gain*region.limit)
                # Any coefficients on nodes k+1..n determine the rest by a
                # descending triangular solve on ordinary binomial measurements.
                for upper in product(range(-cap,cap+1),repeat=spec.size):
                    x=[0]*(spec.k+1)+list(upper)
                    for j in range(spec.k,-1,-1):
                        target=gain*((-1)**j*spec.moments[j])
                        x[j]=target-sum(comb(i,j)*x[i] for i in range(j+1,spec.n+1))
                    self.assertGreater(sum(map(abs,x)),cap)

    def test_public_bits(self):
        data=json.loads(Path("results/bits/summary.json").read_bytes())
        for name,row in data["cases"].items():
            k,n=map(int,name.split("-"))
            spec=Spec(k,n)
            left=geometry(spec,"left")
            center=geometry(spec,"center")
            for g,key in ((left,"left"),(center,"center")):
                result=Run(g,"mrv-span","middle",key).solve()
                self.assertEqual(result["result"]["bits"],row["bits"])
            self.assertEqual(left.real,center.real)
            self.assertEqual(left.near,center.near)

    def test_bad_actor(self):
        spec=Spec(2,5,(1,))
        with self.assertRaises(ValueError):
            Run(geometry(spec),lambda p,a,g:None).solve()

    def test_weight_validation(self):
        for bad in ((0,1,1,1,1),(1,2),(False,2,3,4,5)):
            with self.assertRaises(ValueError):
                Spec(2,4,noise=bad)


if __name__=="__main__":
    unittest.main()
