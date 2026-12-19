import importlib.util
import unittest
from pathlib import Path
from algofoundry.sources import source
from algofoundry.grid import Grid, corners
from algofoundry.matrix import synthesize
from algofoundry.specialize import signatures, choose


@unittest.skipUnless(importlib.util.find_spec("numpy"), "requires NumPy for gradients")
class TestGraph(unittest.TestCase):
    def test_gradient_and_native(self):
        import numpy as np
        from algofoundry.graph import Batch, init, save, load, collect, forward, objective
        path = Path("build/test-gradient.af")
        w=init(71)
        save(w,path)
        rows,_ = collect(source("dense",5,701),13,path,width=6,teacher="graph",audit=True)
        b=Batch(rows)
        w=load(path)
        loss,grad=objective(w,b)
        self.assertTrue(0 < loss < 10)
        for arr,g in zip(w,grad):
            idx=np.unravel_index(np.argmax(abs(g)),g.shape)
            old=arr[idx]
            arr[idx]=old+1e-5
            up=objective(w,b)[0]
            arr[idx]=old-1e-5
            down=objective(w,b)[0]
            arr[idx]=old
            self.assertAlmostEqual((up-down)/2e-5,g[idx],places=6)
        y=forward(w,b)[0][b.ids]
        for obs,row in zip(y,rows):
            np.testing.assert_allclose(obs[:len(row["ids"])],np.array(row["score"])/1e6,
                                       atol=5.001e-7,rtol=0.)

    def test_compilation_equivalence(self):
        from algofoundry.graph import init, save, load
        from algofoundry.specialize import compile_scores
        self.assertEqual(len(list(signatures())),70)
        path=Path("build/test-compilation.af")
        # Only untrained weights and unit fixtures are used here.
        for k in [103,109,113]:
            save(init(k),path)
            table=compile_scores(load(path))
            for w,h in [(3,3),(5,6),(8,6)]:
                grid=Grid.from_pixels((x,y) for x in range(w) for y in range(h)
                                      if (x,y)!=(2,2))
                src,_=grid.labels(seed=k)
                p,=synthesize([grid.matrix("tiny",seed=k)],"graph",weights=path,width=128)
                chosen=choose(grid,table,seed=k,audit=True)
                expected=[sorted(src[t] for t in corners(cell) if t in src) for cell in chosen]
                self.assertEqual(expected,[m[1:3] for m in p["trace"]])

    def test_table_audit(self):
        import subprocess
        from algofoundry.graph import save, init
        from algofoundry.specialize import verified_table
        from algofoundry.matrix import SOLVER
        p = Path("build/adversary.af")
        w = init(43)
        save(w,p)
        self.assertEqual(len(verified_table(p)),70)
        for v in w:
            v[:] = 0
        w[5][0],w[6][0] = 20,-38.6
        w[4][0,0],w[10][0,0],w[-2][0] = 100000,100000,100000
        save(w,p)
        r = subprocess.run([str(SOLVER.parent/"table"),str(p)],capture_output=True,text=True)
        # Some libm implementations saturate at both arguments.
        import math
        if math.tanh(20)==1 and math.tanh(-18.6)==-0.9999999999999999:
            self.assertEqual(r.returncode,2)
            self.assertIn("order-sensitive",r.stderr)
