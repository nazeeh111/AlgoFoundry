import json
from pathlib import Path
from random import Random
import unittest
from algofoundry.boundary import schedule,MODEL,compile_program
from algofoundry.grow import task
from algofoundry.matrix import Matrix


class BoundaryTest(unittest.TestCase):
    def setUp(self):
        self.h=json.loads(MODEL.read_bytes())

    def test_all_small_graphs(self):
        n=5
        edges=[(i,j) for i in range(n) for j in range(i)]
        for k in range(1<<len(edges)):
            g=[set() for _ in range(n)]
            for i,(u,v) in enumerate(edges):
                if (k>>i)&1:
                    g[u].add(v)
                    g[v].add(u)
            schedule(g,self.h,audit=True)

    def test_sparse_perturbations(self):
        r=Random(1928)
        for run in range(150):
            n=r.randint(7,50)
            g=[set() for _ in range(n)]
            for j in range(n*2):
                u,v=r.sample(range(n),2)
                if max(len(g[u]),len(g[v]))<4 and r.random()<.74:
                    g[u].add(v)
                    g[v].add(u)
            schedule(g,self.h,audit=True)

    def test_assembled_roots(self):
        for row in json.loads(Path("results/basis/cases.json").read_text()):
            t=Matrix.sets("basis",row["rows"])
            p,proof=compile_program(t,audit=True)
            self.assertEqual(t.direct-len(p["ops"]),row["values"][0])

    def test_heldout(self):
        for k in (1,10,16):
            t=task(4,k)
            p,proof=compile_program(t,audit=True)
            self.assertEqual(t.direct-len(p["ops"]),8*k+1)

    def test_identical_model(self):
        self.assertEqual(MODEL.read_bytes(),Path("results/growth/selected.json").read_bytes())
