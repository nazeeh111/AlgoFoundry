import unittest
from pathlib import Path
from algofoundry.cactus import as_matrix
from algofoundry.cactus_compiler import cycle_blocks,schedule,compile_exact
from algofoundry.cycle_experiment import star,obstruction,signature_graph
from algofoundry.forest import certify
from algofoundry.specialize import signatures, load_table
from verification.forest import check
from verification.structures import independent,tree_criterion
from random import Random


class TestCactus(unittest.TestCase):
    def test_bad_input(self):
        g=[{1,2,3},{0,2,3},{0,1},{0,1}]
        with self.assertRaises(ValueError):
            cycle_blocks(g)

    def test_matrices(self):
        for tree in [star(1),obstruction(),(((),),),(((),()),((),()))]:
            t,f=as_matrix(tree)
            g=signature_graph(f)
            alpha,_=independent(g)
            self.assertEqual(len(schedule(g,audit=True)),alpha)
            self.assertEqual(len(compile_exact(t)["ops"]),t.direct-alpha)

    def test_tree_reduction(self):
        rng=Random(702)
        for i in range(30):
            score={s:rng.randint(0,i+1) for s in signatures()}
            result=certify(score)
            check(score,result)
            self.assertEqual(tree_criterion(score),result["safe"])

    def test_isolated_edge_needs_no_leaf_comparison(self):
        def score(s):
            return 0 if s==(1,) else 2 if len(s)==1 else 1
        scores={sig:score(sig) for sig in signatures()}
        self.assertTrue(tree_criterion(scores))
        self.assertTrue(certify(scores)["safe"])

    def test_deep(self):
        n=1500
        g=[{v for v in (i-1,i+1) if 0<=v<n} for i in range(n)]
        self.assertEqual(len(schedule(g)),n//2)
