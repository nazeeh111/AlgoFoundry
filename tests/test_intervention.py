"""Check the intervention interface without drawing a scored panel."""
from itertools import combinations
from collections import Counter
from unittest import TestCase

from algofoundry.intervention import Private,best,rank
from algofoundry.train_correction import prepare
from algofoundry.scan_search import read
from bench.contact_trial import draw,skeletons
from bench.intervention import random_best


class InterventionTests(TestCase):
    def test_separate_geometry(self):
        bins=skeletons(read("results/correction-inputs.json"))
        def traits(test):
            keys=set()
            for key,spec in draw("fixtures",0,bins,test,True):
                keys.add(repr({k:v for k,v in spec.items() if k not in ("noise","tolerance")}))
            return keys
        a,b=traits(False),traits(True)
        self.assertEqual((len(a),len(b),len(a&b)),(21,7,0))

    def test_access_after_retraining(self):
        t=prepare(read("results/correction-inputs.json")[0])
        a,b=Private(t),Private(t)
        p=(0,)*t.h
        a.submit(p)
        self.assertEqual(len(t.log),1)
        self.assertEqual(len(b.log),0)
        with self.assertRaises(ValueError):
            b.rank_rows(p)
        a.fork().submit((1,)*t.h)
        self.assertEqual(len(a.log),1)
        self.assertEqual(len(t.log),2)
        self.assertEqual(b.submit(p),a.log[p])

    def test_eligible_ties_and_exact_subsets(self):
        values=[6,5,5,4,2,7,4,6]
        for k in range(1,len(values)+1):
            counts=Counter(min(x) for x in combinations(values,k))
            self.assertEqual(random_best(values,k)["minima"],dict(counts))
        scores=[dict(index=i,gap=g,moved=m,loss=t)
                for i,(g,m,t) in enumerate([(1,1,0),(0,0,1),(0,1,1),(0,1,2),(2,1,0)])]
        order=[2,1,3,4,0]
        self.assertEqual(rank(scores,"gap",order),[4,0,2,3,1])
        self.assertEqual(rank(scores,"error",order),[3,2,1,4,0])
        self.assertEqual(rank(scores,"random",order),order)
        self.assertEqual(best(6,[6,7,8]),-1)
        self.assertEqual(best(6,[5,4,4]),1)
