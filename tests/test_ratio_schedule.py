from fractions import Fraction as F
from itertools import permutations
from unittest import TestCase

from algofoundry.ratio_schedule import optimal, order_peak, prefix_peak, smooth


class Schedule(TestCase):
    def test_known_positions(self):
        self.assertEqual(prefix_peak(1), (0, 1))
        self.assertEqual(prefix_peak(8)[1], F(265, 4))
        w = smooth(8, F(1, 100))
        v, order = optimal(w)
        self.assertGreater(v, F(1, 2))
        self.assertLess(v, max(order_peak(w, range(8))))
        self.assertEqual(v, max(order_peak(w, order)))

    def test_small_brute_force(self):
        for w in ([2, 3, 5, 7], [1, 2, 1], [1, 4, 6, 4, 1], [23, 5, 16, 4, 21, 19]):
            a, path = optimal(w)
            all_peaks = [max(order_peak(w, p)) for p in permutations(range(len(w)-1))]
            self.assertEqual(a, min(all_peaks))
            self.assertEqual(a, max(order_peak(w, path)))

    def test_invalid(self):
        for f, args in (
            (prefix_peak, (0,)), (smooth, (5, 1)), (smooth, (4, .5)), (optimal, ([1]*18,)),
            (order_peak, ([1, 2, 3], [0, 0])), (order_peak, ([1, 2], [False])),
        ):
            with self.subTest(f=f, args=args), self.assertRaises(ValueError):
                f(*args)
