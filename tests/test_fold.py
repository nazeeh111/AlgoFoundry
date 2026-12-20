import json
from pathlib import Path
import unittest
from algofoundry.aggregate import objective, ARITIES, CODES
from algofoundry.advise import advise
from algofoundry.cactus_compiler import squares
from algofoundry.grow import materialize
from algofoundry.grow_test import field
from algofoundry.matrix import Matrix
import numpy as np


class Fold(unittest.TestCase):
    def test_group_and_point_disagree(self):
        g = list(map(set,json.loads(Path("examples/five.json").read_bytes())))
        for path,answer in [(None,True),("model/parity-control.json",False)]:
            self.assertEqual(advise(g,[1,3],path)["unsafe_group"],answer)
            for u in (1,2,3):
                self.assertEqual(advise(g,[u],path)["unsafe_group"],u!=2)

    def test_two_real_inputs(self):
        for i,count in [(1,0),(2,12)]:
            raw = json.loads(Path(f"examples/query-{i}.json").read_bytes())
            _,g = squares(Matrix.sets("test",raw))
            z = field(materialize(1338),g)
            proposed = [j for j,t in enumerate(z) if t==max(z)]
            y = advise(g,proposed)
            self.assertEqual((y["vertices"],len(proposed),sum(y["point_warnings"])),(184,36,count))
            self.assertEqual(y["unsafe_group"],bool(count))

    def test_no_empty_or_duplicate_or_out_of_scope(self):
        for moves in ([],[1,1],[True],[0],[3]):
            with self.assertRaises(ValueError):
                advise([{1},{0,2},{1}],moves)

    def test_derivative(self):
        rng=np.random.default_rng(7373)
        w=rng.normal(0,.2,size=sum(ARITIES))
        live=rng.uniform(size=len(CODES))<.05
        _,grad=objective(w,live)
        for j,e in enumerate(np.eye(len(w))*1.e-6):
            self.assertAlmostEqual(grad[j],(objective(w+e,live)[0]-objective(w-e,live)[0])/2.e-6,places=7)

    def test_release_identity(self):
        self.assertEqual(Path("results/aggregate/selected.json").read_bytes(),Path("model/fold.json").read_bytes())
        initial=json.loads(Path("results/aggregate/3-joint.json").read_bytes())[0]
        self.assertEqual(initial["versions"][-1],json.loads(Path("model/parity-control.json").read_bytes()))
