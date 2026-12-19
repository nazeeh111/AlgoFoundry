import random
import unittest
from itertools import product
from algofoundry.matrix import Matrix, synthesize, execute, validate
from algofoundry.proof import optimum, component_optimum, lower_bound


def examples():
    rng = random.Random(701)
    for idx in range(60):
        n, m = rng.randrange(1, 5), rng.randrange(1, 5)
        edges = tuple((a,b,x,y,0) for a,b,x,y in product(range(m),range(n),range(3),range(2))
                      if (x==0 and y==0) or rng.random()<.45)
        yield Matrix("case-"+str(idx), n, m, edges)


class TestFactor(unittest.TestCase):
    def test_oracles(self):
        pool = list(product(range(2), range(2), range(2), [0], [0]))
        tasks = []
        for mask in range(1, 256):
            edges = tuple(p for i,p in enumerate(pool) if mask>>i & 1)
            if len({e[0] for e in edges})<2 or len({e[1] for e in edges})<2:
                continue
            tasks.append(Matrix(f"tiny-{mask}",2,2,edges))
        for t,p in zip(tasks, synthesize(tasks, audit=True)):
            exact = optimum(t)
            self.assertEqual(component_optimum(t),exact)
            self.assertLessEqual(lower_bound(t),exact)
            self.assertEqual(t.direct-p["cap"],lower_bound(t))
            self.assertGreaterEqual(len(p["ops"]), exact)
            self.assertEqual(optimum(t.transpose()), exact + t.m - t.n)

    def test_multiple_channels(self):
        tasks = list(examples())
        for side in ["forward","reverse","both"]:
            result = synthesize(tasks,"random",side=side,audit=True,attempts=2)
            rebuilt = synthesize(tasks,"random",side=side,rebuild=True,attempts=2)
            def field(i,x,y,z):
                return (-1)**i * (877*x + 113*y + 7919*i + z*z)
            for t,p,other in zip(tasks,result,rebuilt):
                self.assertEqual(p["ops"],other["ops"])
                expected = [0]*t.m
                for r,c,x,y,z in t.edges:
                    expected[r] += field(c,x-4,y+5,z+3)
                self.assertEqual(execute(p,field,(-4,5,3)),expected)

    def test_certified_separation(self):
        t = Matrix.sets("sets", [[0,1,2,3],[0,1,2,3],[4,5,6],[4,5,6]])
        p, = synthesize([t],audit=True)
        self.assertEqual(len(p["ops"]), 5)
        self.assertEqual(component_optimum(t), 5)
        self.assertEqual(p["components"], 2)

    def test_budget(self):
        tasks = list(examples())[:10]
        for policy in ["uct","look","beam","greedy","roll","random","cap","mass"]:
            for t,p in zip(tasks,synthesize(tasks,policy,budget=2,attempts=20)):
                self.assertLessEqual(p["states"], 1+2*len(t.edges))
                self.assertEqual(p["curve"][-1][1], len(p["ops"]))
                self.assertLessEqual(validate(t,p), len(p["ops"]))

    def test_interrupted_rollout(self):
        # A later branch is interrupted while the first has already
        # reached an optimum certified by the doubling bound.
        t = Matrix("roll-interrupt",1,1,tuple((0,0,x,0,0) for x in range(16)))
        for method in ["roll","beam"]:
            p, = synthesize([t],method,budget=1,width=12,timeline=True)
            self.assertEqual(len(p["ops"]),4)
            self.assertEqual(p["curve"][-1],[4,4])
            self.assertEqual(p["states"],17)
            self.assertEqual(len(p["times"]),len(p["curve"]))
            self.assertEqual([m[6] for m in p["trace"]],[8,4,2])
