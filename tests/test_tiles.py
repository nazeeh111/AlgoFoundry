"""Exhaust the development shapes and small priority ties before registration."""
from itertools import product
from math import prod
from random import Random
from unittest import TestCase
from algofoundry.tiles import Region,nearest_two
from algofoundry.trial_priority import schedule


class TileTests(TestCase):
    def test_endpoints(self):
        rng=Random(17061)
        for _ in range(250):
            x=[rng.randrange(-30,95) for _ in range(rng.randrange(2,15))]
            unit=rng.randrange(1,24)
            start=0
            last=None
            for stop,i,j in nearest_two(x,unit):
                self.assertNotEqual((i,j),last)
                for t in range(start,stop+1):
                    self.assertEqual([i,j],sorted(range(len(x)),key=lambda q:(x[q]-2*t)**2)[:2])
                start=stop+1
                last=(i,j)
            self.assertEqual(start,2*unit+1)

    def test_small_sets(self):
        for kind,power in (("line",1),("ball",2)):
            for w in [(1,2,3),(1,4,4),(2,1)]:
                for n in range(5,15):
                    shape=Region(kind,n,w)
                    points=[v for v in product(*(range(1+n//a) for a in w))
                            if sum(a*j**power for a,j in zip(w,v))<=n]
                    for extra in (0,1):
                        spec=shape.schedule(extra)
                        result=shape.calibrate(spec)
                        self.assertEqual(spec["size"],len(points))
                        self.assertEqual(schedule(spec)["ranges"],spec["ranges"])
                        def count(r):
                            return len({tuple(a//b for a,b in zip(z,r)) for z in points})
                        self.assertEqual(result["entries"],[count(r) for r in spec["programs"]])
                        dyadic=min((count(r),r) for r in product(*[[1<<k for k in range(1+(n//a).bit_length())] for a in w])
                                   if prod(r)*count(r)<=spec["capacity"])
                        self.assertEqual(dyadic,(result["dyadic"],tuple(result["power"])))
                        self.assertEqual(len(result["entries"]),len(result["failed"]))
                        for i,r in enumerate(spec["programs"]):
                            h=count(r)
                            self.assertEqual(result["failed"][i],h*prod(r)>spec["capacity"] or 8*h>9*result["best"])

    def test_ambiguous_cases(self):
        self.assertEqual(list(nearest_two([0,0,0,8],3)),[(2,0,1),(6,3,0)])
        with self.assertRaises(ValueError):
            list(nearest_two([0]))
        with self.assertRaises(ValueError):
            Region("line",1,(2,))
        with self.assertRaises(ValueError):
            Region("ball",7,(1,2)).sizes([1,0])
