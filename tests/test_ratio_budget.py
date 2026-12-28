"""Decision boundaries, public examples, and integer-arithmetic invariants."""
from decimal import Decimal
from fractions import Fraction as F
from math import comb
from unittest import TestCase

from algofoundry.ratio_budget import (
    aligned, fixed_safe, frontier, indicator, influence, invert, minimum,
    protect, transport, witness, worst,
)


class Budget(TestCase):
    def test_one_step_and_no_error(self):
        self.assertEqual(worst(1, 1), ((0, 1), F(1, 2)))
        self.assertTrue(fixed_safe(1, [], 10**50))
        self.assertFalse(fixed_safe(1, [0], F(1, 2)))
        self.assertTrue(fixed_safe(1, [0], F(499, 1000)))
        a, b = list(frontier(1))
        self.assertEqual(a.polynomial, (0, 0))
        self.assertEqual(a.decimal(), Decimal("Infinity"))
        self.assertEqual(b.decimal(), Decimal("0.5"))
        self.assertEqual(minimum(1, 0), b)
        self.assertEqual(minimum(1, F(1, 2)), a)
        self.assertEqual(minimum(1, F(1, 2), H=1), protect(1, 0, H=1))

    def test_two_sides_of_the_middle(self):
        self.assertEqual(influence(5), [1, 9, 31, 49, 31])
        self.assertEqual(worst(5, 2), ((2, 4), F(1, 160)))
        plan = protect(5, 2)
        self.assertEqual((plan.left, plan.stop, plan.mass, plan.shift), (2, 4, 41, 0))
        for allowed in [(0, 1, 2), (0, 1, 4)]:
            self.assertFalse(fixed_safe(5, allowed, F(1, 82)))
            self.assertTrue(fixed_safe(5, allowed, F(1, 83)))
        self.assertEqual(protect(4, 1).polynomial, (16, 46))
        self.assertEqual(protect(7, 1).polynomial, (896, 1483))
        self.assertEqual(protect(8, 2).polynomial, (0, 2976))

    def test_exact_comparison_beyond_float_range(self):
        n = 1024
        free = protect(n, 0)
        self.assertEqual(free.mass, (3**n-1)//2)
        self.assertFalse(free.safe(F(1, 3**n-1)))
        self.assertTrue(free.safe(F(1, 3**n)))
        self.assertEqual(minimum(n, F(1, 3**n-1)).protected, 1)
        self.assertEqual(minimum(n, 1).protected, n)
        plan = minimum(32, F(1, 10**6))
        self.assertEqual((plan.left, plan.stop, plan.mass), (4, 32, 39744))

    def test_endpoint_rows_end_to_end(self):
        n, H = 12, 3
        for s in (1, 2, 5, 12):
            limits, e = worst(n, s, H)
            active = range(*limits)
            rows = list(aligned(n, active, e))
            for w in rows:
                for i in range(n):
                    r = w[i+1]*(i+1)/(w[i]*(n-i))
                    self.assertEqual(max(r, 1/r), 1+e if i in active else 1)
            self.assertEqual(max(indicator(w, H) for w in rows), 1)
            self.assertTrue(fixed_safe(n, active, e-F(1, 10**40), H))
            self.assertFalse(fixed_safe(n, active, e, H))
            self.assertFalse(fixed_safe(n, active, 10, H))

    def test_exact_row_and_common_distortion(self):
        for n in range(1, 15):
            w = [comb(n, i) for i in range(n+1)]
            self.assertEqual(transport(w), [0]*n+[1])
            self.assertEqual(indicator(w), 0)
            u = [v*F(8, 7)**(n-i) for i, v in enumerate(w)]
            self.assertEqual(indicator(u), 2*(F(8, 7)**n-1))
            self.assertEqual(indicator([5*x for x in u]), indicator(u))
            a, b = witness(u)
            self.assertEqual(sum(x*y for x, y in zip(a, w)), 0)
            self.assertEqual(sum(x*y for x, y in zip(b, w)), 1)
            self.assertEqual(sum(x*y for x, y in zip(a, u)), indicator(u))
        self.assertEqual(invert([-2, 2, -2, 2, -2, 0]), [-2, 4, -8, 16, -32, 62])

    def test_large_shape_and_ties(self):
        for n in range(1, 151):
            w = influence(n)
            self.assertEqual(sum(w), (3**n-1)//2)
            seen = {}
            for i, v in enumerate(w):
                if v in seen:
                    self.assertEqual((i-seen[v]) % 2, 0)
                seen[v] = i
            for a, b, c in zip(w, w[1:], w[2:]):
                self.assertLessEqual((n+2)**2*a*c, (n*b)**2)
            for p in frontier(n):
                self.assertEqual(p.mass, sum(sorted(w)[:n-p.protected]))

    def test_invalid(self):
        for f, args in (
            (influence, (True,)), (worst, (2, 0)), (worst, (2, 3)),
            (worst, (2, 1, 0)), (protect, (3, False)), (protect, (1, 2)),
            (minimum, (3, 0.1)), (minimum, (3, -1)), (indicator, ([1, False],)),
            (indicator, ([1],)), (indicator, ([0, 1],)), (witness, ([1, 1], 0)),
            (fixed_safe, (3, [-1], 0)), (fixed_safe, (2, [2], F(1, 2))),
            (fixed_safe, (3, [True], 0)), (fixed_safe, (1, [], F(-1))),
        ):
            with self.subTest(f=f, args=args), self.assertRaises(ValueError):
                f(*args)
        with self.assertRaises(ValueError):
            list(aligned(2, [], 0))
