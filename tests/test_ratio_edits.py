"""Extremal examples and guardrails for edits of a measured row."""
from fractions import Fraction as F
from math import comb
from unittest import TestCase

from algofoundry.ratio_budget import indicator, transport, witness
from algofoundry.ratio_edits import example, extremal, infinitesimal, one_edit, restore


class Corrections(TestCase):
    def test_isolated_signal_and_observed_ratio(self):
        w = [F(5, 4), 3, 1]
        self.assertEqual(transport(w), [F(-3, 4), 1, 1])
        self.assertEqual(indicator(w, 1), F(7, 4))
        # Assign orders 0 and 2 to target, 1 to rival. The target is weakened.
        a, b, c = transport(w)
        self.assertEqual(abs(b/(c+a)), 4)
        r, t = witness(w, 1)
        self.assertEqual(sum(x*y for x, y in zip(w, r)), F(7, 4))
        self.assertEqual(sum(x*y for x, y in zip(w, t)), 1)

    def test_correction_loses_strict_win(self):
        n, d = 8, F(1, 100)
        row, i = extremal(n, d)
        self.assertEqual(i, 5)
        self.assertEqual(indicator(row), F(1, 50))
        repaired = restore(row, [i])
        self.assertEqual(indicator(repaired), F(51388, 19925))
        self.assertEqual(indicator(repaired), 2*one_edit(n, d))
        x = example(n, d, 2)
        self.assertTrue(x["certified_before"])
        self.assertFalse(x["certified_after"])
        for w, before in ((row, True), (repaired, False)):
            score = lambda z: abs(sum(t*u for t, u in zip(w, z, strict=True)))
            self.assertEqual(score(x["rival"]) < score(x["target"]), before)
        self.assertEqual(one_edit(5, F(1, 2)), F(91, 16))

    def test_composition_and_scale(self):
        w = [F(1, 3), 6, 8, 3, 4, F(9, 7)]
        x = restore(w, [0, 3])
        self.assertEqual(x, restore(restore(w, [3]), [0]))
        self.assertEqual(x, restore([7*v for v in w], [0, 3, 0]))
        self.assertEqual(restore(w, range(5)), tuple(comb(5, i) for i in range(6)))
        self.assertEqual(indicator(restore(w, [])), indicator(w))
        for i in range(5):
            ratio = F(5-i, i+1) if i in {0, 3} else F(w[i+1], w[i])
            self.assertEqual(F(x[i+1], x[i]), ratio)

    def test_limit_and_zero(self):
        self.assertEqual(infinitesimal(1), 1)
        self.assertEqual(infinitesimal(2), F(3, 2))
        self.assertEqual(one_edit(20, 0), 0)
        for n in range(2, 18):
            d = F(1, 10**20)
            row = [d.denominator*comb(n, i)-comb(n-1, i) for i in range(n+1)]
            ratio = indicator(restore(row, range(n%2, n, 2)), H=1)/d
            self.assertLessEqual(infinitesimal(n), ratio)
            self.assertLessEqual(ratio, infinitesimal(n)/(1-d))

    def test_invalid(self):
        for f, args in (
            (one_edit, (4, F(1, 4))), (one_edit, (10, 0.3)), (one_edit, (8, 1)),
            (one_edit, (6, -1)), (infinitesimal, (False,)), (restore, ([1], [])),
            (restore, ([1, 0], [])), (restore, ([1, True], [])), (restore, ([1, 2], [1])),
        ):
            with self.subTest(f=f, args=args), self.assertRaises(ValueError):
                f(*args)
