"""Check both order calculations on small systems by explicit permutations."""
from fractions import Fraction
from itertools import permutations
from unittest import TestCase

from bench.priority_study import name, pairs
from bench.quiet_orders import probability
from verification.priority import integral


class PriorityTests(TestCase):
    def test_first_failure_distribution(self):
        choices = [frozenset((0, 1, 2)), frozenset((1, 2, 3, 4)), frozenset((0, 1, 3))]
        for a in choices[0]:
            for b in choices[1]:
                for c in choices[2]:
                    clauses = list(zip((a, b, c), choices, strict=True))
                    count = sum(all(min(options, key=order.index) == d for d, options in clauses)
                                for order in permutations(range(5)))
                    edges = frozenset((x, y) for x, group in clauses for y in group if x != y)
                    exact = Fraction(count, 120)
                    self.assertEqual(integral(edges), exact)
                    self.assertEqual(probability(clauses), exact)

    def test_coupling_can_exclude_a_marginal_extreme(self):
        left = frozenset(((576, 292),))
        right = frozenset(((292, 576),))
        self.assertEqual(integral(left), Fraction(1, 2))
        self.assertEqual(integral(right), Fraction(1, 2))
        self.assertEqual(integral(left | right), 0)
        self.assertEqual(integral(frozenset()), 1)

    def test_all_additions_and_contrasts(self):
        comps = list(pairs())
        self.assertEqual(len(comps), len(set(comps)))
        self.assertEqual(len(comps), 97)
        for i in range(16):
            for bit in (1, 2, 4, 8):
                if not i & bit:
                    self.assertIn((name(i | bit), name(i)), comps)
