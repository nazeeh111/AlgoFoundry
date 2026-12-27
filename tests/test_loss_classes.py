"""Compare the sparse accounting to a literal product of integer parameters."""
from collections import Counter
from itertools import product
from random import Random
import unittest
from algofoundry.loss_classes import distribution,losses
from bench.instrument_sensitivity import probability


class ResponseClasses(unittest.TestCase):
    def test_small(self):
        rng=Random(73456)
        for n in range(1,13):
            for _ in range(6):
                rows=[dict(key=str(i),features={"x":rng.randrange(-2,6)},
                           loss=[[[0,1,rng.randrange(3)],[2,4,rng.randrange(3)]],
                                 [[0,0,rng.randrange(3)],[1,4,rng.randrange(3)]]]) for i in range(n)]
                opt=dict(boxes=[dict(cut=[0,3],feature="x",low=[[1,0,2],[0,2,2]],
                               high=[[0,0,4]])],fixed=[[1,2,3]],all_cuts=82,midpoints=22)
                actual=distribution(rows,opt)
                def oracle(t,g,l,r):
                    def loss(row):
                        j,v=(g,l) if row["features"]["x"]<=t else (0,r)
                        return next(z for a,b,z in row["loss"][j] if a<=v<=b)
                    return tuple(map(loss,rows))
                for vec,ts in zip(actual,[range(4),[2]],strict=True):
                    expected=Counter(oracle(99,1,v,None) for v in (2,3))
                    for t,(g,l),r in product(ts,[(1,0),(1,1),(1,2),(0,2)],range(5)):
                        expected[oracle(t,g,l,r)] += 1
                    self.assertEqual({losses(q,n):w for q,w in vec.items()},expected)

    def test_tails(self):
        for arr in [(),(1,),(2,2,1),(6,3,1,6,1),(1,2,1,2,1,3,1)]:
            for p in range(-sum(arr)-1,sum(arr)+2):
                tail=sum(sum(x*y for x,y in zip(signs,arr))>=p
                         for signs in product((-1,1),repeat=len(arr)))
                self.assertEqual(probability(arr,p)*(2**len(arr)),tail)

    def test_malformed_partition(self):
        for cost in (True, -1, 3, 1.5):
            row=dict(key="q",loss=[[[0,1,cost]]])
            with self.assertRaisesRegex(ValueError,"loss partition"):
                distribution([row],dict(fixed=[[0,0,1]],boxes=[]))
        with self.assertRaisesRegex(ValueError,"incomplete"):
            distribution([dict(key="x",loss=[[[0,0,1]]])],dict(fixed=[[0,0,1]],boxes=[]))
