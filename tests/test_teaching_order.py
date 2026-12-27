"""Small, adversarial exhaustive checks for the teaching bounds."""
from itertools import combinations, permutations, product
from random import Random
from unittest import TestCase

from algofoundry.query_order import Plan, charge
from algofoundry.teaching_order import (capped_gap, first_bounds, immediate, intervals,
    old_extreme, pending, screening)


def orders(d, root, rows):
    tails = list(permutations(i for i in range(d) if i != root))
    for x in sorted({x[root] for x,_ in rows}):
        for low,high in product(tails,repeat=2):
            yield Plan((root,),root,x,low,high)


def cost(p, data):
    return sum(charge(p,x,h) for x,h in data)


class TeachingTests(TestCase):
    def test_bank_discount_exhausts_every_subset(self):
        rng = Random(56)
        fixed = Plan((2,0,1),None,None,(),())
        for repeat in range(12):
            rows = [([rng.randrange(4) for _ in range(3)],
                     {i for i in range(1,8) if rng.random() < .25}) for _ in range(10)]
            if not repeat:
                for x,h in rows:
                    x[0] = 1
            source, extra = rows[:5], rows[5:]
            for rate in (1,2,3):
                cap = capped_gap(source,extra,fixed,0,rate)
                empirical = []
                for p in orders(3,0,rows):
                    for k in range(len(extra)+1):
                        for sample in combinations(extra,k):
                            data = (*source,*sample)
                            empirical.append(cost(p,data)-cost(fixed,data)+k*rate)
                self.assertEqual(min(empirical),cap["gap"])
                self.assertEqual(cap["price"],rate)
                self.assertTrue(all(w > 0 for j,w in cap["bonus"]))

    def test_lexicographic_ties_and_compulsory_reads(self):
        rng = Random(81)
        for _ in range(9):
            base = [([rng.randrange(2) for _ in range(4)],
                     {i for i in range(1,16) if rng.random() < .1}) for _ in range(12)]
            enlarged = [(x,h|{rng.randrange(1,16)}) for x,h in base]
            first,delayed = first_bounds(enlarged)
            for i in range(4):
                possible = list(orders(4,i,enlarged))
                best,negative = min((cost(w,enlarged),-cost(w,base)) for w in possible)
                self.assertEqual([best,-negative],old_extreme(i,enlarged,base))
                self.assertLessEqual(first[i],best)
                self.assertEqual(immediate(i,enlarged,pending(enlarged))[0],best)
            straight = [Plan(t,None,None,(),()) for t in permutations(range(4))]
            self.assertLessEqual(delayed,min(cost(w,enlarged) for w in straight))

    def test_cube_and_repeated_terms(self):
        groups = {(1,):1,(1,2):2,(1,2,3):4,(2,3):6,(3,):1}
        fixed,full = frozenset({0}),frozenset(range(6))
        leaves = list(intervals(groups,full,fixed))
        def gain(s):
            return sum(m for q,m in groups.items() if s.intersection(q))
        for mask in range(1,64,2):
            s = {k for k in full if mask >> k & 1}
            matches = [(high,low) for high,low in leaves if low <= s <= high]
            self.assertEqual(len(matches),1)
            self.assertEqual([gain(i) for i in matches[0]],[gain(s)]*2)

    def test_perfect_continuation_and_no_proof(self):
        a = Plan((0,1,2),None,None,(),())
        b = Plan((2,0,1),None,None,(),())
        rows = [([0,0,0],s) for s in ({3},{3,6},{4},set())]
        self.assertEqual(screening(rows,rows,a,b),[0])
        self.assertEqual(first_bounds(rows)[0],[9,9,9])
        with self.assertRaises(ValueError):
            capped_gap(rows,[],b,0,0)
