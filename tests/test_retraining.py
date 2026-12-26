"""Cross-check independent trial reconstruction on unscored inputs."""
from collections import Counter
from copy import deepcopy
from fractions import Fraction
from itertools import combinations
import json
from unittest import TestCase

from algofoundry.scan_search import read
from bench.contact_trial import draw,generate,learn,skeletons
from verification.contacts import sample,sign,r
from verification.intervention import distribution


class IndependentTests(TestCase):
    def test_sign(self):
        self.assertEqual(sign([0]*18)["probability"],"1")
        self.assertEqual(sign([1]*4+[0]*14)["positive"],False)
        self.assertTrue(sign([1]*5+[0]*13)["positive"])
        self.assertEqual(sign([2,3,1,4,-1,-1,0])["probability"],"11/32")
        self.assertFalse(sign([1]*17+[-18])["positive"])

    def test_uniform_subset(self):
        values=[6,5,3,7,4,5,3,4,8,9]
        expected=Counter(min(5,min(u)) for u in combinations(values,3))
        row=distribution(values,5)
        sel=row["random"]
        self.assertEqual(row["winners"],[2,6])
        self.assertEqual(sel["minima"],{str(k):v for k,v in expected.items()})
        self.assertEqual(Fraction(sel["mean"]),Fraction(sum(expected.elements()),sel["count"]))

    def test_separation(self):
        bank=skeletons(read("results/correction-inputs.json"))
        for flag in (False,True):
            self.assertEqual(list(sample("fixtures",0,flag)),list(draw("fixtures",0,bank,flag,True)))

    def test_cold(self):
        bank=skeletons(read("results/correction-inputs.json"))
        tasks,rows=generate("fixtures",0,bank,False,True)
        report,_=learn("fixtures",0,tasks,rows)
        report=json.loads(json.dumps(report))
        cases=[r["Replay"](v["reference"]["proof"]) for v in rows]
        w,log,section=r["cold"](cases,report["stages"])
        self.assertEqual(w,report["baseline"])
        self.assertEqual(r["check_contacts"](cases,log,section,report["scores"],report["extra"]),2)
        for i,v in report["variants"].items():
            a,_,_=r["cold"](cases,v["stages"],int(i))
            self.assertEqual(a,v["alternative"])
            after,fresh=r["recheck"](cases,log,w,a,v["fit"])
            self.assertEqual((after,fresh),(v["trained"],v["fresh"]))
        wrong=deepcopy(report["stages"])
        wrong[0]["measured"]+=1
        with self.assertRaisesRegex(ValueError,"training divergence"):
            r["cold"](cases,wrong)
        bad=deepcopy(report["scores"])
        bad[-1]["loss"]+=1
        with self.assertRaisesRegex(ValueError,"ranking inputs"):
            r["check_contacts"](cases,log,section,bad,report["extra"])
