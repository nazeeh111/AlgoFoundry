"""Exhaustive small-world tests of planning with a provisional completion."""
from itertools import combinations, product
from random import Random
from unittest import TestCase

from algofoundry.anticipate import design,PrefixModel
from algofoundry.trace_fit import learn
from algofoundry.two_attempts import START, Policy, Segment

try:
    from .test_trace_fit import table,run
except ImportError:
    from test_trace_fit import table,run


class Plans(TestCase):
    def test_no_feedback(self):
        with self.assertRaisesRegex(ValueError,"feedback"):
            PrefixModel(2,None,Segment(START,Policy.axis("next","gradient")))

    def test_shortest_plans(self):
        rng=Random(146126)
        nontrivial=0
        for _ in range(120):
            trees=[table(rng,2) for i in range(3)]
            def forecast(i,x,y):
                return run(trees[i],4,x,y)
            books=[{} for g in trees]
            learn(books,forecast,4,capped=True)
            observed=set((i,p) for i,g in enumerate(books) for p in g)
            planned,_,results=design(books,forecast,4)
            nontrivial+=bool(planned)
            # At the real minimizers every outcome must be known.
            # Elsewhere the optimistic cost must strictly exceed the minimum.
            fields=[]
            for x,y in product(range(5),repeat=2):
                v=[forecast(i,x,y) for i in range(len(trees))]
                sequence=[[(i,t.path) for t in q] for i,q in enumerate(v)]
                loss=[sum(not t.success for t in q) for q in v]
                fields.append((sequence,loss))
            def total(row,i):
                return sum(row)-(row[i] if i>=0 else 0)
            best=[min(total(row,i) for _,row in fields) for i in range(-1,len(trees))]
            self.assertEqual(best,[f.loss for f in results])
            def sufficient(extra):
                supplied=observed|set(extra)
                for sequence,loss in fields:
                    seen=[next((j for j,z in enumerate(q) if z not in supplied),len(q))
                          for q in sequence]
                    if all(a==len(q) for a,q in zip(seen,sequence)):
                        continue
                    forced=list(map(min,seen,loss))
                    if any(total(forced,i)<=best[i+1] for i in range(-1,len(trees))):
                        return False
                return True
            self.assertTrue(sufficient(planned))
            rest={(i,p) for i,g in enumerate(trees) for p in g}-observed
            for n in range(len(planned)):
                self.assertFalse(any(map(sufficient,combinations(rest,n))))
        self.assertGreater(nontrivial,2)
