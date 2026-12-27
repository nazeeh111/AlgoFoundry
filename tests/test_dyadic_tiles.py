"""Compare the monotone search to literal occupied cells and to every shape of tile."""
from itertools import combinations_with_replacement
from unittest import TestCase
from algofoundry.dyadic_tiles import exact,greedy,Staircase,example


class Padded(TestCase):
    def test_explicit(self):
        for z in combinations_with_replacement(range(6),5):
            heights=z[::-1]
            if not heights[0]:
                continue
            runs=tuple((i+1,h) for i,h in enumerate(heights)
                       if h and (i==4 or h!=heights[i+1]))
            shape=Staircase(runs)
            pts={(x,y) for x,h in enumerate(heights) for y in range(h)}
            expected={}
            for u in (1,2,4,8):
                for v in (1,2,4,8):
                    count=len({(x//u,y//v) for x,y in pts})
                    self.assertEqual(shape.count(u,v),count)
                    expected[u,v]=count
            for exponent in range((len(pts)-1).bit_length(),7):
                cap=1<<exponent
                best=exact(shape.count,cap)
                self.assertEqual(best.entries,min(k for (u,v),k in expected.items() if u*v*k<=cap))
                self.assertLessEqual(best.probes,2*exponent+1)
                for prefer in (True,False):
                    picked=greedy(shape.count,cap,prefer)
                    self.assertLessEqual(picked.slots,cap)
                    self.assertTrue(picked.entries==best.entries or
                                    8*picked.entries**2<=cap*best.entries**2)

    def test_scaling(self):
        for k in [*range(2,40),64,128,256,512]:
            m=1<<k
            tied,unique=example(m)["examples"]
            self.assertEqual(8*tied["greedy"]["entries"]**2,2*m*m*(2*m)**2)
            self.assertEqual(unique["greedy"]["entries"],m*m-2)
            tied,unique=example(m,True)["examples"]
            self.assertEqual(tied["greedy"]["entries"],2*m*m)
            self.assertEqual(unique["greedy"]["entries"],2*m*m-1)

    def test_invalid(self):
        for rows in ((),((1,2),(2,4)),((1,2),(1,1)),((3,0),)):
            with self.assertRaises(ValueError):
                Staircase(rows)
        for capacity in (0,3,True,8):
            with self.assertRaises(ValueError):
                exact(Staircase(((3,3),)).count,capacity)
        with self.assertRaises(ValueError):
            example(2)
