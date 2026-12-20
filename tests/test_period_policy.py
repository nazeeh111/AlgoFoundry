"""Gradient, exact-edit and source checks. No final-panel cases."""
import subprocess
from pathlib import Path
import os
import tempfile
import unittest
import numpy as np
from algofoundry.periodic import curvature,slopes
from algofoundry.period_search import (build,initialize,loss_gradient,random,encode)
from algofoundry.period_policy import (library,work_inputs,run,compile_model,I)
from algofoundry.period_rl import (initialize as start,predict,derivative,policy,engine,
                                   Q,A,ACTIONS,LEVELS,learn,arrangement)
from algofoundry.train_period import batch
from algofoundry.period_trial import rollout


class SearchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        so=Path(cls.temp.name)/"period.so"
        subprocess.run([os.environ.get("CXX","c++"),"-std=c++17","-shared","-fPIC",
                        "-O2","kernels/period.cpp","-o",str(so)],check=True)
        cls.fn=library(so)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_metric_gradient(self):
        s=build(11)
        w=initialize(101)
        data=batch(s,random("test"),16,13)
        _,gradient=loss_gradient(w,s.eig,*data)
        self.finite(w,lambda:loss_gradient(w,s.eig,*data)[0],gradient)

    def test_feedback_gradient(self):
        w=start(101)
        prob,h=predict(w)
        counts=random("test").integers(0,30,prob.shape)/100.
        grad=derivative(w,h,counts-prob*counts.sum(axis=1,keepdims=True))
        self.finite(w,lambda:float((counts*np.log(predict(w)[0])).sum()),grad,5.e-8)

    def finite(self,model,f,gradient,tolerance=1.e-8):
        for key,a in model.items():
            for index in np.ndindex(a.shape):
                old=a[index]
                a[index]=old+1.e-6
                above=f()
                a[index]=old-1.e-6
                below=f()
                a[index]=old
                self.assertAlmostEqual((above-below)/2.e-6,gradient[key][index],delta=tolerance)

    def test_integer_increment_formula(self):
        for p in (7,11,17,31):
            rng=random("development")
            state=rng.integers(0,p,p)
            space=build(p)
            self.assertEqual(space.representatives(state),slopes(p,state.tolist()))
            for s in (space,build(p,rng.permutation(p))):
                direct=curvature(s.representatives(state),p)
                self.assertEqual(direct,(s.residual(state)*2*p*p).tolist())

    def test_exact_state_machine(self):
        p=11
        space=build(p)
        e=engine(self.fn,space)
        inputs=work_inputs(space,"independent",4,25)
        draws=random("samples").integers(Q,size=(4,25),dtype=I)
        for actor in ("exact","adaptive","square","switch","uniform",predict(start(211))[0]):
            result,_=rollout(e,actor,*inputs,draws)
            for i,trial in enumerate(result["trials"]):
                state=inputs[0][i].copy()
                last=[-1]*p
                running=10**30
                stagnant=0
                for t,(energy,choice,eligible,code) in enumerate(trial["path"]):
                    x=space.residual(state)
                    self.assertEqual(int(len(x)*(x@x)-x.sum()**2),energy)
                    if choice<0:
                        self.assertEqual(t,trial["iterations"])
                        break
                    if energy<running:
                        stagnant=0
                        running=energy
                    else:
                        stagnant+=1
                    adaptive=isinstance(actor,str) and actor=="adaptive"
                    m=code%A
                    random_edit=(adaptive and stagnant>=5 and (stagnant-5)%6==0) or (not adaptive and m==0)
                    matrices=e.mat[4 if adaptive else m]
                    q1,q2=matrices
                    exact=isinstance(actor,str) and actor=="exact"
                    available=[]
                    mul,add,tenure=inputs[1][i,t]
                    for a in range(1,p):
                        for b in range(p):
                            if b==state[a]:
                                continue
                            trial_state=state.copy()
                            trial_state[a]=b
                            y=space.residual(trial_state)
                            d=(y[:-1]-y[-1])-(x[:-1]-x[-1])
                            if not np.any(d) or (np.ptp(y)>0 and last[a]>=t):
                                continue
                            cost=2*(x[:-1]-x[-1])@q1@d+d@q2@d
                            if exact:
                                cost=len(y)*(y@y)-y.sum()**2
                            if random_edit:
                                cost=0
                            idx=a*p+b
                            available.append((np.ptp(y)!=0,int(cost),-int((idx*mul+add)%(p*p)),idx))
                    self.assertEqual(len(available),eligible)
                    self.assertEqual(min(available)[-1],choice)
                    a,b=divmod(choice,p)
                    state[a]=b
                    last[a]=t+(int(tenure) if adaptive else 2)
                self.assertEqual(state.tolist(),trial["final"])

    def test_failures_reach_budget(self):
        space=build(17)
        pool=engine(self.fn,space)
        inputs=work_inputs(space,"under-budget",10,1)
        draws=random("draws").integers(Q,size=(10,1),dtype=I)
        for actor in ("random","adaptive",predict(start(101))[0],initialize(211)):
            result,_=rollout(pool,actor,*inputs,draws)
            failed=[r for r in result["trials"] if not r["success"]]
            self.assertTrue(failed)
            for row in failed:
                self.assertEqual(row["iterations"],1)
                self.assertEqual(len(row["path"]),2)

    def test_curriculum(self):
        schedule=((11,),(13,),(17,))
        original=arrangement(101,schedule,8,"learn")
        flat=arrangement(101,schedule,8,"flat")
        self.assertNotEqual(original,flat)
        self.assertEqual(sorted(original),sorted(flat))
        pool={p:engine(self.fn,build(p)) for p in (11,13,17)}
        history=learn(pool,101,schedule,8)
        self.assertNotEqual(history["checkpoints"][0],history["checkpoints"][24])
        self.assertTrue(any(z["success"] for z in history["history"]))


if __name__=="__main__":
    unittest.main()
