"""Exhaustive dynamic-section checks and counterexamples to incomplete evidence."""
import copy
from fractions import Fraction as F
from itertools import combinations,product
import json
from math import factorial,prod
from pathlib import Path
import unittest
from algofoundry.bit_budget import find,near_sets,reconstruct
from verification.stencil import extremum
from verification.bits import verify_geometry


class DyadicTest(unittest.TestCase):
    def test_section_decisions(self):
        for k in range(1,6):
            for r in range(k+1,k+5):
                ref=extremum(k,r)
                data=find(k,r,ref)
                limit=verify_geometry(data,ref)
                for row in data["trials"]:
                    gain=1<<row["bits"]
                    def ok(v):
                        x=reconstruct(k,r,gain,v)
                        return sum(map(abs,x))<=gain*limit
                    if row["rectangle"]<=5000:
                        found=any(ok(v) for v in product(*(range(l,h+1) for l,h in row["box"])))
                        self.assertEqual(found,bool(row["found"]))

    def test_exact_dyadic(self):
        # Second differences of step two give the real optimum exactly.
        out=find(2,4,extremum(2,4))
        self.assertEqual(len(out["trials"]),3)
        self.assertEqual(out["trials"][-1]["found"]["x"],[1,0,-2,0,1])
        self.assertEqual(out["real"],"1")

    def test_exchange_coverage(self):
        for k in range(2,8):
            r=k+4
            real=extremum(k,r)
            budget=F(101,100)*F(real["path"][-1]["norm"])
            full=[]
            for s in combinations(range(r+1),k+1):
                cost=sum(F(factorial(k),prod(abs(i-j) for j in s if i!=j)) for i in s)
                if cost<=budget:
                    full.append(s)
            self.assertEqual(near_sets(k,r,real)[0],full)

    def test_tampering(self):
        data=json.loads(Path("results/bits/08-15.json").read_bytes())
        real=json.loads(Path("results/real-stencils.json").read_bytes())["real_certificates"]["8-15"]
        verify_geometry(data,real)
        for change in ("point","missing","support","coordinate","gain","extent"):
            obj=copy.deepcopy(data)
            if change=="point":
                obj["points"][0][-2]+=1
            if change=="missing":
                obj["points"].pop()
            if change=="support":
                obj["near"].pop()
            if change=="coordinate":
                obj["points"][0][1]+=1
            if change=="gain":
                obj["trials"][-1]["found"]["x"][0]-=1
            if change=="extent":
                obj["trials"][-2]["box"][0][0]+=1
            with self.assertRaises(ValueError):
                verify_geometry(obj,real)


if __name__=="__main__":
    unittest.main()
