import copy
from fractions import Fraction as Q
from math import comb
from pathlib import Path
import unittest
from algofoundry.interaction import Algebra,histogram
from algofoundry.interaction_compile import header
from algofoundry.realize import fit,free,LEAF
from algofoundry.learn_interactions import teacher


def stars(parent,truncate):
    degree=[0]*len(parent)
    for i,j in enumerate(parent):
        if j>=0:
            degree[i]+=1
            degree[j]+=1
    if truncate:
        return sum(comb(t,2)+comb(t,3) for t in degree)
    return sum(2**t-1-t for t in degree)


def paths3(p):
    degree=[0]*len(p)
    for i,u in enumerate(p):
        if u>=0:
            degree[i]+=1
            degree[u]+=1
    return sum((degree[i]-1)*(degree[u]-1) for i,u in enumerate(p) if u>=0)


class TestInteractions(unittest.TestCase):
    def test_five_labels(self):
        for key in ("matching","reliability","pairs","mixture","distance"):
            get=teacher(key)
            m,run=fit(get)
            self.assertEqual([u["measurements"] for u in run["updates"]],[2,5])
            self.assertEqual(m,Algebra.from_payload(m.payload()))
            self.assertEqual(len({r["tree"] for r in run["history"]}),5)
            for n in range(1,5):
                for p in [[-1]+list(range(n-1)),[-1]+[0]*(n-1)]:
                    self.assertEqual(m.response(p),get(p))
        self.assertEqual(Algebra.load("model/interaction.json"),fit(teacher("matching"))[0])
        self.assertEqual(free(((LEAF,),)),free((LEAF,LEAF)))

    def test_base_and_limits(self):
        for a,b in [(0,0),(0,1),(3,-1),(Q(2,3),Q(-4,7))]:
            model,_=fit(lambda p:a*len(p)+b*(len(p)-1))
            self.assertEqual(model.width,2)
            self.assertEqual(model.response([]),0)
            self.assertEqual(model.rows([]),([],[]))
            self.assertEqual(model.response([-1,0,1,0]),4*a+3*b)
            self.assertEqual(model.response([-1,0,1,0],[1]),b)
            self.assertEqual(model.response([-1,0,1,0],[2,1]),0)

    def test_blind_spots(self):
        a,log1=fit(lambda p:stars(p,True))
        b,log2=fit(lambda p:stars(p,False))
        self.assertEqual(log1,log2)
        self.assertEqual(a,b)
        for n in (3,5,10,47):
            p=[-1]+list(range(n-1))
            self.assertEqual(stars(p,True),stars(p,False))
            self.assertEqual(a.response(p),stars(p,True))
        p=[-1,0,0,0,0]
        self.assertEqual((stars(p,True),stars(p,False),a.response(p)),(10,11,11))
        model,log=fit(paths3,repair=True)
        self.assertEqual(len(log["history"]),3)
        self.assertEqual((model.response([-1,0,1,2]),paths3([-1,0,1,2])),(0,1))

    def test_rows(self):
        m=Algebra.load("model/interaction.json")
        p=[-1,0,0,1,3,-1,5]
        self.assertEqual(m.response(p,[2,4]),-1)
        self.assertEqual(m.response(p,[4,4,2]),-1)
        self.assertEqual(m.response(p,[2,6]),0)
        self.assertEqual(m.rows(p,[0,0,3,0,-5,0,2])[1][2],5)
        self.assertEqual(histogram(*m.rows(p),p)["001"],3)
        for ids in ([0],[7],[1,True],[-1]):
            with self.assertRaises(ValueError):
                m.response(p,ids)
        with self.assertRaises(ValueError):
            m.rows([-1,1])
        with self.assertRaises(ValueError):
            m.rows([-1,0],[1,0])
        with self.assertRaises(ValueError):
            m.rows([-1,0],[0,.1])

    def test_compiler_uses_projection(self):
        m=Algebra.load("model/interaction.json")
        self.assertEqual(header(m),Path("kernels/interaction_weights.hpp").read_text())
        for i in range(3):
            bad=copy.deepcopy(m.payload())
            bad["mark"][2][i]+=1
            with self.assertRaises(ValueError):
                header(Algebra.from_payload(bad))
        with self.assertRaises(ValueError):
            header(fit(teacher("reliability"))[0])
