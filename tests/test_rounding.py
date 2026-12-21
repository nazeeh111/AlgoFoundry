"""Check exact conditional rounding, order recombination and every gradient."""
from collections import Counter
from fractions import Fraction as F
from itertools import permutations
from math import factorial
from unittest import TestCase
import numpy as np
from algofoundry.round_space import Request,exchange
from algofoundry.rounding import nearest,features,frame,proposal,generate
from algofoundry.round_dag import collect
from algofoundry.round_model import Actor,Batch,start,encode,scores


class Rounding(TestCase):
    def test_unbiased_half_ties(self):
        for i in range(-31,32):
            for d in (1,2,3,4,5,12,300):
                self.assertEqual(nearest(i,d),round(F(i,d)))

    def test_conditioning(self):
        for request in (Request("derivative",8,6),Request("forecast",2,4),
                        Request("missing",3,4,2),Request("change",2,3,3)):
            current=frame(exchange(request)).at_gain(137)
            m=[F(a,current.den) for a in current.mean]
            P=[[F(x,current.den*current.scale) for x in row] for row in current.cov]
            while len(m)>1:
                j=len(m)//2
                y,current=current.take(j)
                self.assertEqual(y,round(m[j]))
                remain=[i for i in range(len(m)) if i!=j]
                m=[m[i]+P[i][j]*(y-m[j])/P[j][j] for i in remain]
                P=[[P[i][l]-P[i][j]*P[l][j]/P[j][j] for l in remain] for i in remain]
                self.assertEqual(m,[F(a,current.den) for a in current.mean])
                self.assertEqual(P,[[F(x,current.den*current.scale) for x in row] for row in current.cov])

    @staticmethod
    def graphs():
        o=exchange(Request("derivative",5,4,noise=(2,4,7,3,2,2,5,4,5,3)))
        f=frame(o)
        return [g for a in [127,251,512,769,1024,2048]
                for g in [collect(o,a,f,True)] if g.root>=0]

    def test_factorial_and_credit(self):
        graphs=self.graphs()
        self.assertTrue(len(graphs)>=2)
        weights=start(27)
        expected=[]
        for graph in graphs:
            o=exchange(graph.spec)
            gain=graph.gain
            beginning=frame(o).at_gain(gain)
            objective=mass=0.
            counts=Counter()
            for order in permutations(beginning.labels):
                f=beginning
                z=[0]*graph.spec.size
                p=1.
                for i in order:
                    j=f.labels.index(i)
                    if len(f.labels)>1:
                        s,_=scores(weights,np.array(features(f)))
                        probs=np.exp(s-s.max())
                        p*=probs[j]/probs.sum()
                    z[i],f=f.take(j)
                v=o.spec.construct(z,gain)
                cost=o.spec.norm(v)
                counts[cost]+=1
                mass+=p
                objective+=p*int(cost>gain*o.limit)
            self.assertEqual(graph.evidence["orders"],sorted([k,v] for k,v in counts.items()))
            self.assertEqual(sum(counts.values()),factorial(graph.spec.size))
            self.assertAlmostEqual(mass,1.)
            expected.append(objective)
        self.assertAlmostEqual(Batch(graphs,loss="fail").objective(weights)[0],np.mean(expected))

    def test_all_gradients_and_descent(self):
        data=Batch(self.graphs())
        w=start(31)
        loss,g=data.objective(w)
        self.assertGreater(np.linalg.norm(g["direct"]),1.e-7)
        for k,u in w.items():
            for index in np.ndindex(u.shape):
                old=u[index]
                u[index]=old+1.e-5
                plus=data.objective(w)[0]
                u[index]=old-1.e-5
                minus=data.objective(w)[0]
                u[index]=old
                self.assertAlmostEqual((plus-minus)/2.e-5,g[k][index],delta=1.e-7)
        for k,v in g.items():
            w[k]-=1.e-2*v
        self.assertLess(data.objective(w)[0],loss)

    def test_single_trajectory(self):
        opt=exchange(Request("derivative",5,4))
        f=frame(opt)
        actor=Actor(encode(start(10)))
        calls=[]
        def count(x):
            calls.append(len(x))
            return actor(x)
        a=proposal(opt,f,128,count)
        self.assertEqual(calls,[4,3,2])
        self.assertEqual(sorted(a["order"]),[0,1,2,3])
        self.assertEqual(a["cost"],opt.spec.test(a["x"],128))
        with self.assertRaises(ValueError):
            generate(f,lambda _:7)
