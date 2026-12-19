import itertools
import unittest
from algofoundry.bridge import encode, pullback
from algofoundry.matrix import Matrix, synthesize, validate
from algofoundry.proof import optimum


class TestBridge(unittest.TestCase):
    def test_all_three_by_three(self):
        points = list(itertools.product(range(3),range(3)))
        problems = []
        for bits in range(1,512):
            e = [(i,j,0,0,0) for k,(i,j) in enumerate(points) if bits>>k & 1]
            if len({v[0] for v in e})==len({v[1] for v in e})==3:
                problems.append(Matrix(f"matrix-{bits}",3,3,tuple(e)))
        lifted = list(map(encode,problems))
        for A,t,p in zip(problems,lifted,synthesize(lifted,policy="random",attempts=2)):
            self.assertEqual(optimum(A)+2, optimum(t))
            self.assertEqual(len(pullback(A,p)["ops"]),len(p["ops"])-2)

    def test_tall_and_wide(self):
        for n,m in [(4,1),(1,6),(4,5),(5,4)]:
            t = Matrix.sets("complete", [range(n) for _ in range(m)])
            for method in ["greedy","look","random","roll"]:
                p,=synthesize([encode(t)],method)
                validate(t,pullback(t,p))

    def test_long_chain(self):
        a = Matrix.sets("long", [range(1010)])
        t = encode(a)
        p = dict(task=t.name,inputs=1,
                 ops=[[i,0,t.edges[i+1][2],0,0] for i in range(1009)],
                 out=[[1009,0,0,0]])
        self.assertEqual(len(pullback(a,p)["ops"]), 1009)
