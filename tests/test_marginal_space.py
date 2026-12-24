from collections import Counter
from itertools import permutations
from unittest import TestCase
from verification.marginal_space import possible,intersection


class MixtureSpace(TestCase):
    def test_vertex(self):
        # Compare determinant ratios against planted coordinates.
        for point in ((5,6,7),(0,2,3),(-2,1,2)):
            axes=((2,3,8),(3,9,1),(4,1,5))
            planes=[(*p,sum(v*w for v,w in zip(p,point))) for p in axes]
            for args in permutations(planes):
                meet=intersection(*args)
                if min(point)<0:
                    self.assertIsNone(meet)
                else:
                    i,j,k,h=meet
                    self.assertGreater(h,0)
                    self.assertEqual((i,j,k),tuple(h*w for w in point))
        self.assertIsNone(intersection((1,1,1,1),(2,2,2,2),(0,0,1,1)))

    def test_half_even(self):
        self.assertFalse(possible((5,[]),(0,[]),True,Counter()))
        self.assertTrue(possible((0,[]),(5,[]),False,Counter()))
        self.assertTrue(possible((6,[]),(0,[]),True,Counter()))
        self.assertFalse(possible((0,[]),(6,[]),False,Counter()))
        self.assertTrue(possible((0,[(0,0,2,10000)]),(60,[]),True,Counter()))

    def test_interior_peak(self):
        # At the all-positive vertex the maximum is six. Every
        # coordinate face yields at most four.
        a=(0,[(1,1,1,0)])
        b=(0,[(2,0,0,4),(0,2,0,4),(0,0,2,4)])
        self.assertTrue(possible(a,b,True,Counter()))
        self.assertFalse(possible(a,(1,b[1]),True,Counter()))

    def test_univariate_hinges(self):
        for u in range(1,5):
            for v in range(u,7):
                for shift in range(-12,13):
                    # Direct maximum at zero or the single negative hinge.
                    maximum=max(0,u*11-3*v)
                    r=possible((shift,[(u,0,0,3)]),(0,[(v,0,0,11)]),True,Counter())
                    self.assertEqual(r,(shift-5)*v+maximum>0)
