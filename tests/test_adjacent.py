"""Check alternative integer paths, the per-reading model and both gradients."""
from dataclasses import asdict
from fractions import Fraction as F
from unittest import TestCase
import numpy as np

from algofoundry import marginal,adjacent_model
from algofoundry.adjacent import chain,tree,submit,RULES
from algofoundry.adjacent_data import follow
from algofoundry.adjacent_signals import Sensors,generate,expand
from algofoundry.round_space import exchange,Request
from algofoundry.rounding import frame,proposal
from verification.round_obstruction import conditional


def fixture(size=4):
    spec=Request("change",3,size,2,tuple(1+i%3 for i in range(4+size)))
    opt=exchange(spec)
    gain=16
    root=frame(opt)
    schedule=chain(root,gain)
    obs,costs,coordinates=tree(opt,gain,schedule)
    sensor=Sensors.make(opt,gain,schedule)
    raw=np.concatenate(expand(sensor,schedule,True))
    data=dict(spec=asdict(spec),bits=4,real=str(opt.real),limit=str(opt.limit),costs=costs)
    return opt,root,schedule,sensor,data,obs,coordinates,raw


class AdjacentTests(TestCase):
    def test_every_path(self):
        for size in (2,3,4,5):
            opt,base,schedule,sensor,data,layers,outputs,raw=fixture(size)
            self.assertEqual(proposal(opt,base,16,"smallest")["coords"],outputs[0])
            s=base.at_gain(16)
            mu=[F(v,s.den) for v in s.mean]
            K=[[F(x,s.den*s.scale) for x in row] for row in s.cov]
            for code,out in enumerate(outputs):
                prefix={}
                for j,step in enumerate(schedule[1]):
                    y=conditional(mu,K,prefix,step.label)
                    nearest=round(y)
                    choice=(code>>(size-j-2))&1 if j<size-1 else 0
                    v=nearest+choice*(1 if nearest<=y else -1)
                    self.assertEqual(out[step.label],v)
                    prefix[step.label]=v
            for rule in RULES:
                i=follow(layers,rule)
                self.assertEqual(submit(opt,16,schedule,rule)["coords"],outputs[i])

    def test_symmetric_scales(self):
        opt,base,schedule,sensors,d,layers,outputs,raw=fixture()
        for code in range(8):
            seq=iter(map(int,format(code,"03b")))
            got,steps=generate(sensors,schedule,lambda x:next(seq),True)
            self.assertEqual(got,outputs[code])
            y=sensors.root.copy()
            u=schedule[0]
            for k,item in enumerate(schedule[1]):
                v=got[item.label]
                delta=float(v-F(u[item.pivot],item.den))
                y+=sensors.columns[k]*delta
                u=item.child(u,v)
            B=16*float(opt.limit-opt.real)
            x=opt.spec.construct(got,16)
            np.testing.assert_allclose(y*B,np.array(x)*opt.spec.weights,atol=1.e-9)
            self.assertAlmostEqual((np.abs(y)-y*sensors.delta).sum(),
                                   (d["costs"][code]-16*float(opt.real))/B,places=9)
        w=marginal.initialize(101)
        x=raw[0]
        A,p=marginal.effective(w)
        np.testing.assert_allclose(p.sum(),1.)
        code=marginal.value(x,A,p)
        expected=[]
        for hand in x:
            loss=0.
            for row in hand:
                a,r,*q=row
                for t,u in zip(np.array(q)@A,p):
                    loss+=u*(r-a+(abs(a+t)+abs(a-t))/2)
            expected.append(loss)
        np.testing.assert_allclose(code,expected)

    def test_gradients(self):
        _,_,_,_,m,x,_,q=fixture(5)
        for w,loss in ((marginal.initialize(101),marginal.Batch.build([(m,q)]).objective),
             (adjacent_model.initialize(101),adjacent_model.Batch.make([(m,x)]).loss)):
            old,grad=loss(w)
            self.assertGreater(old,0)
            self.assertEqual(old,loss(w,False))
            self.assertGreater(sum(np.linalg.norm(v) for v in grad.values()),0.)
            for k,v in w.items():
                for index in list(np.ndindex(v.shape))[::3]:
                    here=v[index]
                    v[index]=here+1.e-6
                    a=loss(w,False)
                    v[index]=here-1.e-6
                    b=loss(w,False)
                    v[index]=here
                    self.assertAlmostEqual(float(grad[k][index]),(a-b)*.5e6,delta=1.e-6)

    def test_permutation(self):
        _,_,_,_,_,_,_,q=fixture()
        A,p=marginal.effective(marginal.initialize(101))
        rng=np.random.default_rng(2)
        np.testing.assert_allclose(marginal.value(q,A,p),
                       marginal.value(q[:,:,rng.permutation(q.shape[2]),:],A,p))
