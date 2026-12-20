"""Adversarial examples for the direction, realization and optimality checks."""
import copy
import json
from itertools import accumulate,product
from math import comb
import unittest
from algofoundry.scan import catalog,solve,step,run,reverse,load
from algofoundry.scan_search import derive
from algofoundry.scan_hosts import case,network,populations
from algofoundry.hosts import program
from algofoundry.scan_bound import census
from verification.scan_bound import replay
from verification.scan_graphs import audit


class ScanTest(unittest.TestCase):
    def test_saturation_counterexample(self):
        row=[-2,14,-42,70,-70,42,-14,2]
        self.assertEqual(run(load(),row),7)
        self.assertEqual(reverse(load(),(-2,),7),tuple(row))

    def test_piecewise_ambiguity(self):
        for w,d in catalog()[::53]:
            for h in (-3,0,2):
                for y in range(-3,4):
                    values=[i for i in range(-60,61) if step(w,h,i)==y]
                    self.assertEqual(solve(w,h,y),values[0] if len(values)==1 else None)

    def test_arrays(self):
        f=load()
        for x in product((-1,0,1),repeat=5):
            first=next((j for j in range(5) if sum(t*comb(i,j) for i,t in enumerate(x))),None)
            self.assertEqual(run(f,x),first)

    def test_both_signs_at_one_type(self):
        row=derive([1,0,-3,2],2)
        self.assertEqual(populations(row,2),([2,0,0,2],[1,0,3,0]))
        for aligned in (True,False):
            first=program(network(row,2,1,aligned)[0])
            second=program(network(row,2,1,not aligned)[0])
            v=first.lift(first.unit)
            self.assertEqual(v[3],v[7])
            y=first.lift(first.join(v,v))
            self.assertEqual(y[11:17],(99,99,99,93,93,93))
            back=second.lift(y)
            self.assertEqual((back[3],back[7]),(297,279))
        # Check the public JSON representation, including nested sequences.
        report=json.loads(json.dumps(case(row,2,1)))
        self.assertEqual(audit(report),[19,9,3])
        a,b=report["raw_search"]["values"]
        self.assertEqual(b-a,144)
        report["graphs"][0]["graph_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"adjacency"):
            audit(report)

    def test_certificate(self):
        proof=census(10,16,810)
        replay(proof)
        self.assertEqual(proof["best"]["cost"],592)
        q=proof["best"]["primitive"]
        for _ in range(10):
            self.assertEqual(sum(q),0)
            q=list(accumulate(q))[:-1]
        self.assertEqual(q,[3,14,29,36,29,14,3])
        for key in ("column","visit","best"):
            broken=copy.deepcopy(proof)
            if key=="column":
                broken["columns"][0][0]+=1
            elif key=="visit":
                broken["leaves"]-=1
            else:
                broken["best"]["cost"]-=1
            with self.assertRaises(ValueError):
                replay(broken)
