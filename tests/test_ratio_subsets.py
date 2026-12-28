"""The finite-error interval, parity extremizer and numerical decision."""
from fractions import Fraction as F
from unittest import TestCase

from algofoundry.ratio_budget import indicator
from algofoundry.ratio_edits import infinitesimal, restore
from algofoundry.ratio_subsets import bracket, example, guaranteed, maximum


class Subsets(TestCase):
    def test_orders_one_and_two(self):
        self.assertEqual(maximum(1, 8), 8)
        self.assertTrue(guaranteed(1, F(49, 100)))
        self.assertFalse(guaranteed(1, F(1, 2)))
        self.assertEqual(maximum(2, F(1, 3)), F(1, 2))
        self.assertFalse(guaranteed(2, F(1, 3)))
        self.assertEqual(maximum(2, F(2, 3)), 1)
        self.assertFalse(guaranteed(2, 1, H=1))
        with self.assertRaises(ValueError):
            maximum(2, 1)

    def test_limit_and_endpoints(self):
        for n in range(2, 40):
            c = infinitesimal(n)
            for d in (F(0), F(1, 3)/c, 1/c):
                value = maximum(n, d)
                self.assertLessEqual(d*c, value)
                self.assertLessEqual(value, d*c/(1-d))
                row, edits = example(n, d)
                self.assertEqual(indicator(row, 1), d)
                self.assertEqual(indicator(restore(row, edits), 1), value)
                self.assertEqual(edits, tuple(i for i in range(n) if i%2 == n%2))
                self.assertEqual(guaranteed(n, d), value < F(1, 2))
            self.assertFalse(guaranteed(n, 2/c))

    def test_bracketing(self):
        for n in (1, 2, 3, 4, 17):
            for H in (1, 2, 5):
                a, b = bracket(n, H, steps=9)
                self.assertTrue(guaranteed(n, a, H))
                self.assertFalse(guaranteed(n, b, H))
                self.assertEqual(b-a, F(1, 512*H)/infinitesimal(n))

    def test_bad_data(self):
        for f, args in (
            (maximum, (True, 1)), (guaranteed, (5, -1)), (guaranteed, (5, 0.0)),
            (guaranteed, (0, 0)), (guaranteed, (1, 1, True)), (example, (1, 0)),
            (example, (10, 1)), (bracket, (1, 1, 0)), (bracket, (1, False, 4)),
        ):
            with self.subTest(f=f, args=args), self.assertRaises(ValueError):
                f(*args)
