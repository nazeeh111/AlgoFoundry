"""Use the acquisition interface without supplying teacher parameters."""
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip
import json
import unittest
from algofoundry.complete import complete,LABELS,TREES
from algofoundry.interaction import Algebra
from algofoundry.realize import parents,shape


def case(key):
    path=Path("results/law-output")/(key+".json.gz")
    return json.loads(gzip.decompress(path.read_bytes()))["results"]


def measured(rec):
    names={shape(t):k for k,t in TREES.items()}
    return {names[r["tree"]]:r["value"] for r in rec["history"]}


class Acquisition(unittest.TestCase):
    def test_stepwise(self):
        for name in ("tangent-00","path-only-02","star-only-01","rotation-11","reversal-03"):
            with self.subTest(name=name):
                target=case(name)["final"]
                truth=measured(target)
                observed={}
                for _ in range(8):
                    reply=complete(observed,multiplier=True)
                    self.assertEqual(reply["status"],"need")
                    item=reply["next"]
                    tree=item["tree"]
                    self.assertNotIn(tree,observed)
                    self.assertEqual(LABELS[tuple(item["parent"])],tree)
                    observed[tree]=truth[tree]
                x=complete(observed,multiplier=True)
                self.assertEqual(x["read"],list(truth))
                self.assertEqual(x["model"],target["model"])
                self.assertEqual(x["substitutions"],target["predictions"])

    def test_examples(self):
        x=json.loads(Path("examples/measurements.json").read_bytes())
        self.assertEqual(x,measured(case("tangent-00")["final"]))
        result=complete(x,multiplier=True)
        self.assertEqual(result["substitutions"][0]["label"],469)
        self.assertEqual(result["deductions"],[dict(tree="S6",value=936,reason="associativity")])
        fitted=Algebra.from_payload(result["model"])
        self.assertEqual(fitted.response(parents(TREES["S6"])),936)
        y=json.loads(Path("examples/beyond.json").read_bytes())
        self.assertEqual(y,measured(case("hardest-01")["direct"]))
        self.assertEqual(complete(y)["model"],case("hardest-01")["direct"]["model"])
        self.assertEqual(complete(dict(list(y.items())[:8]))["status"],"need")
        with self.assertRaisesRegex(ValueError,"inconsistent supplied value"):
            complete(y,multiplier=True)

    def test_cold_and_failed_direction(self):
        with TemporaryDirectory() as root:
            out=complete(dict(P1=0,P2=1,P3=1,P4=2,S3=1,P5=2,S4=1),weights=Path(root))
            self.assertEqual(out["measurements"],7)
            self.assertEqual(out["substitutions"],[])
        for name,order in [("path-only-01","fork"),("star-only-02","path")]:
            arm=case(name)[order]
            result=complete(measured(arm),multiplier=True,order=order)
            self.assertEqual(result["model"],arm["model"])
            self.assertEqual(result["deductions"][0]["reason"],"projection")

    def test_isotropic(self):
        # F is the difference between two path-only terms having
        # weights +1,-1 and respective rates 2 and -1. First norm zero.
        def account(p):
            A=[set() for _ in p]
            for i in range(1,len(p)):
                A[p[i]].add(i)
                A[i].add(p[i])
            total=0
            for i in range(len(p)):
                queue=[(i,-1,0)]
                for v,prev,d in queue:
                    if v>i and d>=2:
                        total+=2**(d-2)-(-1)**(d-2)
                    queue.extend((j,v,d+1) for j in A[v] if j!=prev)
            return total
        labels={k:account(parents(t)) for k,t in TREES.items()}
        for flag in (False,True):
            answer=complete(labels,multiplier=flag,order="fork")
            self.assertEqual(answer["measurements"],8 if flag else 10)
            p=[-1,0,1,2,3,2,1,0,5,6,8,3]
            self.assertEqual(Algebra.from_payload(answer["model"]).response(p),account(p))

    def test_rational_and_invalid(self):
        values={k:str(Fraction(v,17)) for k,v in measured(case("tangent-00")["final"]).items()}
        m=Algebra.from_payload(complete(values,multiplier=True,order="fork")["model"])
        self.assertEqual(m.response(parents(TREES["D"])),Fraction(469,17))
        for q in ({"P1":True},{"P1":1.5},{"height":3},{"P3":"hello"}):
            with self.assertRaises(ValueError):
                complete(q)
