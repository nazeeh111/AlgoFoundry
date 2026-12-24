"""Test the exact fitting procedure, including a nonclosed set of responses."""
from fractions import Fraction as F
from itertools import combinations
from random import Random
from unittest import TestCase
from algofoundry.decision_laws import Margin, fit, finite_fit, maximin, point, SCALE


class DecisionLawTests(TestCase):
    def test_game(self):
        self.assertEqual(maximin([[1,0],[0,1]],[2,4])[:3], (F(1,6),(1,2),(1,2)))
        # Degenerate game. Duplicating a column cannot change its price.
        self.assertEqual(maximin([[-2,-2],[-2,-2],[-6,-4]],[1,1,1])[0],-2)
        self.assertEqual(maximin([[-8,5],[4,-7]],[2,2])[0],F(-3,4))

    def test_matches_two_row_envelope(self):
        rng = Random(6702)
        for _ in range(120):
            w = rng.randint(1,9)
            payoffs = [[rng.randint(-8,8),rng.randint(-8,8)] for _ in range(w)]
            den = [rng.randint(1,8) for _ in range(w)]
            lines = [(F(a-b,c),F(b,c)) for (a,b),c in zip(payoffs,den)]
            crossings = {(d-b)/(a-c) for (a,b),(c,d) in combinations(lines,2) if a!=c}
            exact = min(max(a*x+b for a,b in lines)
                        for x in {0,1}|crossings if 0<=x<=1)
            self.assertEqual(maximin(payoffs,den)[0],exact)

    def test_point(self):
        self.assertEqual(point((2,2,0,3),(0,2,0,2),(0,0,2,7)),(1,2,7,2))
        self.assertIsNone(point((2,2,0,3),(0,2,0,4),(0,0,2,7)))
        self.assertIsNone(point((2,2,0,3),(0,2,0,4),(0,0,0,0)))

    def test_unattainable_limit(self):
        # Require E[-min(z,1)] >= 0 and E[z] > 1. Positive mass at
        # z=0 plus an unanchored recession vector could appear to fit.
        f = Margin(0,((1,0,0,1,1),(1,0,0,0,-1)))
        g = Margin(-1,((1,0,0,0,1),))
        self.assertEqual(fit([f,g])["status"],"boundary")
        self.assertEqual(finite_fit([f,g],[False,True])["status"],"infeasible")
        # A vanishing probability at z=n approaches satisfaction.
        for n in (8,16,32):
            p = [(n-2,(0,0,0,1)), (2,(n,0,0,1))]
            self.assertEqual(SCALE*f.expected(p),F(-2,n))
            self.assertEqual(SCALE*g.expected(p),1)
        relaxed = Margin(1,f.terms)
        law = finite_fit([relaxed,g],[False,True])["law"]
        self.assertGreaterEqual(relaxed.expected(law),0)
        self.assertGreater(g.expected(law),0)

    def test_rays_are_anchored_and_constructive(self):
        a = Margin(-10**12,((1,0,0,0,1),))
        b = Margin(-10**8,((0,1,0,0,1),))
        for fitter in (fit,lambda rows:finite_fit(rows,[True,True])):
            p = fitter([a,b])["law"]
            self.assertTrue(all(v[1][-1]>0 for v in p))
            self.assertGreater(min(t.expected(p) for t in (a,b)),0)

    def test_tie_convention(self):
        # 5 units are exactly half of 1e-6.
        pair = [[[0,5,0,0,0]], [[0,0,0,0,0]]]
        a,b = [Margin.from_inputs(pair,j) for j in (0,1)]
        self.assertEqual(a,Margin(0,()))
        self.assertEqual(finite_fit([a],[False])["status"],"fit")
        self.assertEqual(finite_fit([b],[True])["status"],"infeasible")
        with self.assertRaises(ValueError):
            Margin.from_inputs([[[1,2,-1,0,0]],[[0]*5]],1)

    def test_full_and_separated_solutions(self):
        rng = Random(6741)
        for _ in range(60):
            rows = []
            for _ in range(3):
                terms = tuple((*[rng.randint(0,2) for _ in range(3)],rng.randint(0,6),
                               rng.choice([-1,1])) for _ in range(2))
                rows.append(Margin(rng.randint(-5,5),terms))
            a = fit(rows)
            b = finite_fit(rows,[True]*3)
            self.assertEqual(a["status"]=="fit",b["status"]=="fit")
            if a["status"]=="fit":
                self.assertTrue(all(t.expected(a["law"])>0 for t in rows))
                self.assertTrue(all(x>0 for w,v in a["law"] for x in v))
