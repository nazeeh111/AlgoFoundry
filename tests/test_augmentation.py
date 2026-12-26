"""Adversarial checks for a seven-vector extension."""
from fractions import Fraction as F
from pathlib import Path
from unittest import TestCase
import json
import runpy

mod=runpy.run_path(str(Path("verification/extension_bound.py")))
model=mod["m"]


class ExtensionChecks(TestCase):
    def test_seven_recover_every_prior_outcome(self):
        old=json.loads(Path("results/replies/checked.json").read_bytes())
        new=json.loads(Path("results/augmentation/upper-check.json").read_bytes())
        self.assertEqual(new["fixed"],old["fixed"])
        self.assertEqual(new["additional"]["vectors"],1279)
        self.assertEqual(old["additional"]["vectors"],1288)
        cases=new["additional"]["outcomes"]
        self.assertEqual(len(cases),4)
        self.assertEqual(cases,old["additional"]["outcomes"])
        self.assertEqual([c["missing_deletions"] for c in cases],[0]*4)

    def test_lower_witness(self):
        summary=json.loads(Path("results/augmentation/lower-check.json").read_bytes())
        rewards=sum(r[3]*(r[4]+1-r[5]) for r in summary["rivals"])
        self.assertEqual((rewards,summary["surplus"],summary["charge"]),(27,0,4))
        self.assertEqual(len(summary["rivals"]),12)
        self.assertTrue(all(r[6]>r[4]>=r[5] for r in summary["rivals"]))
        self.assertEqual(summary["additional"],7)
        self.assertLess(6*summary["charge"],rewards)

    def test_equality_does_not_fail(self):
        read=mod["known_cost"]
        self.assertEqual(read(("a","b"),{"b":False}),0)
        self.assertEqual(read(("a","b"),{"a":True,"b":False}),0)
        self.assertEqual(read(("a","b"),{"a":False}),1)
        self.assertEqual(read(("a","b"),{"a":False,"b":False}),2)
        self.assertEqual(read(("a","b"),{"a":False,"b":True}),1)

    def test_both_pass_alternatives(self):
        rows=json.loads(Path("results/measurement-model/batch.json").read_bytes())
        data=json.loads(Path("results/augmentation/lower.json").read_bytes())
        self.assertEqual(len(data["successful_curves"]),2)
        for k,code,knots in data["successful_curves"]:
            g=next(t["geometry"] for t in rows if t["task"]==k)
            t=model["Observed"](g)
            v=model["fractions"](t,tuple(map(int,code)))[0]
            price=sum(F(a)*abs(100-b) for b,a in knots)
            mod["test_curve"](knots,v,t.opt,t.opt+t.budget)
            with self.assertRaisesRegex(ValueError,"must be integral and pass"):
                mod["test_curve"](knots,v,t.opt,price-1)
            with self.assertRaisesRegex(ValueError,"different measurements"):
                mod["test_curve"](knots,v[:-1]+(v[-1]+1,),t.opt,t.opt+t.budget)
            with self.assertRaisesRegex(ValueError,"invalid knots"):
                mod["test_curve"](knots+[[0,0]],v,t.opt,t.opt+t.budget)
            self.assertFalse(t.charge)
