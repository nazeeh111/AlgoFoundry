"""Unscored signed instruments and exact transfer envelopes on tiny schedules."""
from itertools import permutations,product
from random import Random
from unittest import TestCase
import json

from algofoundry.signed_fields import suite,SignedField
from algofoundry.read_shift import extremes,lower
from verification.signed_fields import keys,regenerate,readout


class Signed(TestCase):
    def test_physical_models(self):
        records=list(suite("signed-fixture",True))
        names=list(keys(True))
        self.assertEqual(len(records),24)
        self.assertEqual(names,[r["key"] for r in records])
        for row in records:
            spec=regenerate("signed-fixture",row["key"])
            self.assertEqual(json.loads(json.dumps(row["spec"])),spec)
            system=SignedField.parse(spec)
            values=[-8+i**2%17 for i in range(system.rank)]
            self.assertEqual(list(system.measure(values)),readout(spec,values))
        with self.assertRaises(ValueError):
            list(suite("signed-fixture"))

    def test_compulsory(self):
        self.assertEqual(lower(()),12)
        self.assertEqual(lower((1<<11,)),1)
        self.assertEqual(lower((2048|4,)),2)
        self.assertEqual(lower((2048|16,)),3)
        self.assertEqual(lower((3,16|32)),4)

    def test_range_includes_all_threshold_positions(self):
        rng=Random(5840)
        for sample in range(7):
            def points(vals):
                return [(t,tuple(rng.randrange(1,16) for _ in range(rng.randrange(3))),
                         rng.randrange(1,5)) for t in vals]
            train=points([-9,-3,-1,4,4,11])
            test=points([-10,-2,-1,0,0,2,3,4,5,9])
            all_orders=[(2,*q) for q in permutations([0,1,3])]
            def cost(row,c,a,b):
                t=0
                for x,r,w in row:
                    mask=0
                    for j in (a if x<=c else b):
                        mask|=1<<j
                        t+=w
                        if any(mask&h==h for h in r):
                            break
                return t
            items=[(cost(train,c,a,b),cost(test,c,a,b)) for c,a,b in product(range(-1,4),all_orders,all_orders)]
            goal=min(q[0] for q in items)
            ties=[v for u,v in items if u==goal]
            answer=extremes(train,test,[[-1,3]],goal,2,4)
            self.assertEqual((min(ties),max(ties)),(answer["best"],answer["worst"]))
            self.assertEqual(len(answer["partitions"]),4)
