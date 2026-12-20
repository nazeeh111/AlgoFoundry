"""Source-only development tests for the separating inequality."""
import json
from math import comb
from pathlib import Path
from unittest.mock import patch
import unittest
import numpy as np
from algofoundry.guard import decide,grid,quantize,propose
from algofoundry.guard_cases import Task,chart
from algofoundry.guard_runtime import check_pools
from algofoundry.guard_trial import check_stencils,sequence,validate_time
from algofoundry.guard_solver import solve,replay
from algofoundry.guard_source import directions
from algofoundry.train_guard import (initialize,objective,fit,distribution,rearrange,seeded,
                                     SEEDS,BATCH)


class GuardTest(unittest.TestCase):
    def test_gradient(self):
        rng=np.random.default_rng(53)
        w=initialize(211)
        w["gate"][:]=rng.normal(size=(6,24))
        depth=np.arange(2,7)
        x=rng.uniform(-.72,.72,(5,6))*(np.arange(6)<depth[:,None])
        g=np.tile(directions(11,6),(5,1,1))
        _,gradient=objective(w,x,depth,g,.15)
        h=1.e-6
        for name,a in w.items():
            for index in np.ndindex(a.shape):
                old=a[index]
                a[index]=old+h
                plus=objective(w,x,depth,g,.15)[0]
                a[index]=old-h
                minus=objective(w,x,depth,g,.15)[0]
                a[index]=old
                self.assertAlmostEqual(gradient[name][index],(plus-minus)/(2*h),delta=1.e-8)

    def test_sign_and_support(self):
        rng=np.random.default_rng(112)
        for r in (6,12,23,30):
            for d in range(2,7):
                p=grid(r,d)
                a=rng.integers(-27,28,(200,r+1))
                mass=int(np.max(np.abs(a).sum(axis=1)))
                v=a@p.T
                z=rng.normal(size=v.shape)
                self.assertFalse(decide(quantize(z),v,p,mass).any())
                self.assertFalse(decide(-quantize(z),-v,p,mass).any())
                w=initialize(101)
                x=v/(mass*r**(d-1))
                np.testing.assert_array_equal(propose(w,x),-propose(w,-x))

    def test_strict(self):
        p=grid(7,3)
        w=np.array([[255,0,0]]*4,dtype=np.int64)
        rows=np.array([[49,0,0],[50,0,0],[-49,0,0],[-50,0,0]],dtype=np.int64)
        self.assertEqual(decide(w,rows,p,1).tolist(),[False,True,False,True])
        for bad in (-(2**63),2**63-1):
            rows[0,0]=bad
            with self.assertRaises(ValueError):
                decide(w,rows,p,1)
        with self.assertRaises(ValueError):
            decide(w+1,p.T[:4].copy(),p,1)
        with self.assertRaises(ValueError):
            quantize(np.array([[np.nan,0.]]))

    def test_training_controls(self):
        rng=np.random.default_rng(199)
        k=np.array([5,8,10,11,13,14])
        r=k+5
        g=np.zeros((21,6,21))
        for m in r:
            g[m,:,:m+1]=directions(m,6)
        data=k,r,np.full(6,6),np.ones(6),rng.uniform(-1.,1.,(6,6)),g
        baseline=fit(data,101,"learn",16)
        reflected=fit(data,101,"learn",16,reflection=True)
        flat=fit(data,101,"flat",16)
        self.assertEqual(baseline["stream"],reflected["stream"])
        self.assertNotEqual(flat["stream"],baseline["stream"])
        self.assertNotEqual(reflected["checkpoints"][48],baseline["checkpoints"][48])
        self.assertNotEqual(baseline["checkpoints"][0],baseline["checkpoints"][48])

    def test_off_panel_stencil(self):
        task=Task("stencil",3,7,6,2)
        def all_vectors(n,m):
            if not n:
                yield ()
                return
            for c in range(-m,m+1):
                for tail in all_vectors(n-1,m-abs(c)):
                    yield (c,)+tail
        def valid(x):
            return all(sum(a*comb(i,j) for i,a in enumerate(x))==target
                       for j,target in enumerate((0,0,0,-2)))
        reference={v for v in all_vectors(8,6) if valid(v)}
        self.assertTrue(reference)
        for actor in (None,initialize(307),"smooth","fw4"):
            for terminal in (True,False):
                _,found,_=solve(task,actor,terminal=terminal)
                self.assertEqual(len(found),len(reference))
                self.assertEqual(set(map(tuple,found)),reference)
                check_stencils(task,found)
        offset,cols=chart(Task("stencil",3,7,6,1))
        with patch("algofoundry.guard_solver.chart",return_value=(offset,cols)):
            _,wrong,_=solve(task)
            self.assertNotEqual(set(map(tuple,wrong)),reference)
            # Odd gain forces an odd multiple of 8 at minus one. The
            # wrong instance has no feasible vector below this ceiling.
            self.assertEqual(wrong,[])
            with self.assertRaisesRegex(ValueError,"lost baseline stencil"):
                check_stencils(task,wrong)
        with self.assertRaisesRegex(ValueError,"incorrect derivative gain"):
            check_stencils(task,[tuple(-c for c in next(iter(reference)))])

    def test_endpoint_charges(self):
        single=Task("stencil",2,3,4,2)
        row,found,_=solve(single,terminal=True)
        self.assertEqual(found,[[1,-1,-1,1]])
        self.assertEqual((row["leaves"],row["endpoints"],row["charged"]),(1,2,3))

    def test_reordered_batches(self):
        k=np.array([6,7,9,10,11,12,13,14])
        work=1+np.arange(len(k))
        steps=32
        for seed in SEEDS:
            rng=seeded("stream-"+str(seed))
            original=np.array([[rng.choice(len(k),size=BATCH,p=distribution(k,work,i,"learn"))
                                for _ in range(steps)] for i in range(3)])
            intact=rearrange(k,work,seed,steps,"intact").reshape(original.shape)
            self.assertFalse(np.array_equal(original,intact))
            for j in range(steps):
                self.assertEqual(sorted(a.tobytes() for a in original[:,j]),
                                 sorted(a.tobytes() for a in intact[:,j]))
            flat=rearrange(k,work,seed,steps,"flat")
            np.testing.assert_array_equal(np.sort(flat.ravel()),np.sort(original.ravel()))

    def test_timing_provenance(self):
        task=Task("graph",3,5,20)
        top=dict(record="a",task=task.key,inputs="b")
        seed="a"*40
        rows=[dict(round=i,name=name,cpu=1.,elapsed=1.) for i,name in sequence(task,seed)]
        data=dict(identity=top,rows=rows)
        validate_time(data,task,seed,top)
        with self.assertRaises(ValueError):
            validate_time(data,task,seed,dict(top,record="different"))
        rows[0]=rows[-1]
        with self.assertRaises(ValueError):
            validate_time(data,task,seed,top)
        with self.assertRaises(ValueError):
            check_pools([dict(threads=2)])

    def test_source(self):
        data=json.loads(Path("results/scan-bound.json").read_bytes())["entries"]
        actor=initialize(101)
        for entry in data.values():
            for row in entry["proof"]:
                if "columns" not in row:
                    continue
                task=Task("graph",row["k"],row["r"],row["ceiling"]-2*row["r"])
                trial,accepted,history=solve(task,history=True)
                self.assertEqual(trial["leaves"],row["leaves"])
                self.assertEqual(trial["visits"],row["visits"])
                self.assertEqual(len(accepted),row["accepted"])
                if row["leaves"]<10 and row["r"]>row["k"]+2:
                    continue
                for controller in (actor,"radial","fw4"):
                    seen,found,_=solve(task,controller)
                    self.assertEqual(found,accepted)
                    self.assertEqual(seen,replay(task,controller,history))
                for controller in (None,actor):
                    _,found,_=solve(task,controller,terminal=True)
                    self.assertEqual(found,accepted)


if __name__=="__main__":
    unittest.main()
