"""Adaptive lower bounds, forced cut locations and failure to certify."""
from copy import deepcopy
from functools import lru_cache
from random import Random
from unittest import TestCase

from algofoundry.read_memory import Memory,price,synthesize
from verification.read_memory import certify


def brute(examples):
    """Optimize a decision tree that branches on each acquired value."""
    n=len(examples[0][0])
    @lru_cache(maxsize=None)
    def step(mask,rows):
        live=[k for k in rows if not any(r&mask==r for r in examples[k][1])]
        if mask==(1<<n)-1 or not live:
            return 0
        def read(i):
            values={examples[k][0][i] for k in live}
            return len(live)+sum(step(mask|1<<i,tuple(k for k in live if examples[k][0][i]==u))
                                 for u in values)
        return min(read(i) for i in range(n) if not mask>>i&1)
    return step(0,tuple(range(len(examples))))


class MemoryCost(TestCase):
    def test_mandatory_second_read_and_cuts(self):
        data=[]
        for t,j in enumerate([1,2,1,1,2,1]):
            data.extend([((t,)+(0,)*11,(1|1<<j,))]*2)
        # At t=4 the two desired second measurements disagree.
        data.append(((4,)+(0,)*11,(3,)))
        fit=synthesize(data)
        self.assertTrue(fit["exact"])
        self.assertEqual(fit["second_lower"],2*len(data)+1)
        self.assertEqual(fit["minimum_cuts"],4)
        self.assertEqual(fit["extra"],[dict(indices=[8,9,12],minimum=7,one=6,value=4)])
        w=Memory.load(fit["program"])
        self.assertEqual(sum(price(w.order(x),h,12) for x,h in data),fit["second_lower"])
        rows=[(x,[frozenset(i for i in range(12) if s>>i&1) for s in masks]) for x,masks in data]
        self.assertEqual(certify(rows,fit)["forced"],4)
        damaged=deepcopy(fit)
        damaged["program"]["orders"][0][1:3]=reversed(damaged["program"]["orders"][0][1:3])
        with self.assertRaisesRegex(ValueError,"not attained"):
            certify(rows,damaged)
        with self.assertRaisesRegex(ValueError,"thresholds"):
            Memory(0,(3,2),((0,1),)*3)

    def test_certified_matches_any_decision_tree(self):
        gen=Random(77126)
        good=0
        for _ in range(40):
            rows=[]
            for j in range(9):
                x=(gen.randrange(6),gen.randrange(3),gen.randrange(3),gen.randrange(2))
                b=gen.randrange(1,4)
                support=1|1<<b
                rows.append((x,(support,)))
            fit=synthesize(rows)
            if fit["exact"]:
                good+=1
                self.assertEqual(fit["second_lower"],brute(rows))
        self.assertGreater(good,5)

    def test_decline_if_no_separated_first_choice(self):
        rows=[((k,k,k),(3,)) for k in range(5)]
        self.assertFalse(synthesize(rows)["exact"])
        with self.assertRaisesRegex(ValueError,"one-read"):
            synthesize([((1,2,3),(1,))])
