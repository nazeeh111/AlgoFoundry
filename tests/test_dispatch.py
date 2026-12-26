"""Exact counterexamples to unsupported proofs and lazy read order."""
from fractions import Fraction as F
from pathlib import Path
from random import Random
from unittest import TestCase
import json

from algofoundry.dispatch import (ANALYTIC,ERROR,Program,fit,labels,lookup,thresholds)
from algofoundry.readout import Q,catalog,check,readings,sparse
from algofoundry.train_correction import prepare
from verification.dispatch import best_program,intervals,m,rules


class Dispatch(TestCase):
    def test_independent_catalog(self):
        expected=rules(json.loads(Path("results/screen/program.json").read_bytes()))
        self.assertEqual(list(catalog()),expected)
        self.assertEqual(len(sparse(2)),10)
        self.assertEqual(sum(a[-1]<0 for a in sparse(2)),1)
        self.assertEqual(len(sparse(3)),92)
        self.assertEqual(len(catalog()),108)
        row=list(sparse(2)[0])
        row[0]+=1
        with self.assertRaisesRegex(ValueError,"affine"):
            check(row)
        with self.assertRaisesRegex(ValueError,"convex"):
            check(tuple(-x for x in sparse(2)[0]))

    def test_paid_values_and_safe_endpoints(self):
        cuts=thresholds(0,1000)
        for c,want in ((0,True),(999,True),(1000,True),(1001,False),(1041,False)):
            data=[int(v) for v in readings(lambda t:Q*c//1000)]
            seen=[]
            def read(i):
                self.assertNotIn(i,seen)
                seen.append(i)
                return data[i]
            y,n,tests=ANALYTIC.infer(read,cuts)
            self.assertEqual(y,want)
            self.assertEqual(n,len(seen))
            self.assertEqual(n,2)
            self.assertEqual(tests,1)
            self.assertEqual(seen,[2,11 if c<=1000 else 3])
        # A one-tick error under a very fine final price scale would
        # flip the label. A safe read must ask for the price instead.
        data=tuple(int(v) for v in readings(lambda t:Q))
        self.assertEqual(ANALYTIC.infer(data.__getitem__,thresholds(0,Q))[:2],(None,12))
        self.assertEqual(ANALYTIC.infer(data.__getitem__,thresholds(0,Q,0))[:2],(True,2))
        with self.assertRaisesRegex(ValueError,"invalid reads"):
            Program(0,1,(0,1),(2,3))

    def test_adversarial_boxes_and_optimal_costs(self):
        rng=Random(40538)
        cuts=thresholds(0,100000)
        examples=[]
        independent=[]
        for j in range(90):
            knots=[(rng.randint(-240,240),rng.randint(1,650)) for _ in range(4)]
            def f(t):
                return sum(b*abs(t-a) for a,b in knots)
            data=tuple(round(v*100)+rng.choice([-ERROR,ERROR]) for v in readings(f))
            answer,pairs,triples=labels(data,cuts)
            if answer is not None:
                self.assertEqual(answer,f(100)<=100000)
            examples.append((data,(answer,pairs,triples)))
            independent.append((data,{frozenset(i for i in range(12) if p>>i&1)
                                      for p in (*pairs,*triples)}))
        fitted=fit(examples)
        self.assertEqual(fitted,best_program(independent))
        self.assertEqual(fit(examples[:1]*3),best_program(independent[:1]*3))
        for name in ("adaptive","static"):
            program=Program.load(fitted[name])
            for data,hit in examples:
                direct,actual,_=program.infer(data.__getitem__,cuts)
                self.assertEqual(direct,hit[0])
                self.assertEqual(actual,program.cost(data,hit))

    def test_last_split_measurements(self):
        batch=json.loads(Path("results/measurement-model/batch.json").read_bytes())
        for i in (1,205,362,477,599):
            g=batch[i]["geometry"]
            t=prepare(dict(key=batch[i]["task"],spec=g["spec"],bits=g["bits"]))
            geometry=m["Observed"](g)
            cuts=thresholds(t.opt.real*t.gain,(t.opt.limit-t.opt.real)*t.gain)
            path=tuple(j%2 for j in range(t.h))
            read=lookup(t,path)
            x=[read(i) for i in range(12)]
            intervals(geometry,path,x)
            self.assertFalse(t.log or t.submissions)
            answer,_,_=ANALYTIC.infer(read,cuts)
            if answer is not None:
                self.assertEqual(answer,t.submit(path).success)
            x[0]+=100
            with self.assertRaisesRegex(ValueError,"outside certified band"):
                intervals(geometry,path,x)
