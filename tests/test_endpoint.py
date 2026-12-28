"""Boundary cases and real input access for endpoint selection."""
from math import comb
from unittest import TestCase

from algofoundry.endpoint import Plan, exact_linear_cost, prime, report, support_four


def observations(values):
    rows = []
    while values:
        rows.append(values[0])
        values = [tuple(v-u for u, v in zip(a, b, strict=True))
                  for a,b in zip(values, values[1:])]
    return rows


class ReadPair(TestCase):
    def test_ambiguous_tie(self):
        plan = Plan(3, 13)
        self.assertEqual(plan.gap, plan.budget)
        self.assertEqual(plan.status, "ambiguous residues")
        self.assertEqual(plan.collision(), ((13, 2), (26, -2), (39, 1)))
        x = [(1, 0)]*(plan.n+1)
        y = list(x)
        for i, a in plan.collision():
            x[i], y[i] = (a, 0), (0, a)
        u, v = observations(x), observations(y)
        self.assertEqual(u[0], v[0])
        self.assertNotEqual(u[-1], v[-1])
        self.assertEqual([z%13 for z in u[-1]], [z%13 for z in v[-1]])
        with self.assertRaisesRegex(ValueError, "no certificate"):
            plan.select(lambda i: self.fail("unexpected access"))

    def test_actual_difference_arrays(self):
        for p in (Plan(3, 17), Plan(5, 67), Plan(5, 127)):
            raw = [tuple((-2, 1, 2, -1)[i%4] if j == i%3 else 0
                         for j in range(3)) for i in range(p.n+1)]
            z = observations(raw)
            reads = []
            def read(j):
                reads.append(j)
                return z[j]
            self.assertEqual(p.select(read), p.n%3)
            self.assertEqual(reads, [0, p.n])
            fast = p.compile()
            for _ in range(3):
                reads.clear()
                self.assertEqual(fast(read), p.n%3)
                self.assertEqual(reads, [0, p.n])
            self.assertEqual(tuple(sum(comb(p.n, i)*v for i,v in enumerate(t))
                                   for t in zip(*z)), raw[-1])

    def test_linear_baselines(self):
        for n in range(1, 128):
            row = [comb(n, j) for j in range(n+1)]
            cost, modulus = exact_linear_cost(n)
            count = lambda m: sum(v%m != 0 for v in row)
            self.assertEqual(count(4), support_four(n))
            self.assertEqual(cost, count(modulus))
            self.assertEqual(cost, min(count(m) for m in range(3, max(5, n+1))))
        for n, c in ((51,4), (635,6), (1883,6), (3563,8), (90101,12)):
            self.assertEqual(exact_linear_cost(n)[0], c)
        self.assertEqual(report(5, 127)["reads"], [0, 635])

    def test_complete_digit_intervals(self):
        # A bit at x+B encodes an achievable signed sum x in [-B,B].
        for k in (3, 5, 7, 11, 13, 17, 19):
            states = 1
            for j in range(1, k):
                w = comb(k, j)//k
                states = (states | (states << w) | (states << (2*w)) |
                          (states << (3*w)) | (states << (4*w)))
            radius = 2*((1 << k)-2)//k
            self.assertEqual(states, (1 << (2*radius+1))-1)
        self.assertEqual(radius, 55188)

    def test_unresolved_outside_converse(self):
        plan = Plan(23, 7)
        self.assertEqual(plan.status, "unresolved")
        with self.assertRaises(ValueError):
            plan.collision()

    def test_invalid_and_ties(self):
        for args in ((1, 3), (5, 5), (4, 17), (True, 13), (3, 11, 3), (3, 13, 1)):
            with self.assertRaises(ValueError):
                Plan(*args)
        for n in (0, True, 5.0, 1, -7, 21):
            self.assertFalse(prime(n))
        p = Plan(3, 17)
        with self.assertRaisesRegex(ValueError, "tie"):
            p.select(lambda i: (0, 0))
        for a, b in (((2,), (1,)), ((2, 3), (1, 3, 1)), ((2, 3), (1, 1.0))):
            with self.assertRaises(ValueError):
                p.scores(a, b)
        with self.assertRaises(ValueError):
            p.collision()
