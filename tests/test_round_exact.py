"""Cross-check the geometry shortcut and proof on small polynomial responses."""
from copy import deepcopy
from unittest import TestCase
from algofoundry.round_space import Request,exchange
from algofoundry.round_exact import polytope,threshold,certificate
from algofoundry.rounding import frame,proposal
from algofoundry.missing import Profile
from verification.round_proof import verify


class Reference(TestCase):
    def test_fixtures(self):
        modes=set()
        for k in (1,2,3):
            for s in (2,3,4):
                for name,lag in (("missing",1),("missing",2),("change",1),("change",2),("forecast",0),
                                 ("block",0),("derivative",0)):
                    for noise in ((),tuple(1+(k*i+s)%4 for i in range(k+s+1))):
                        spec=Request(name,k,s,lag,noise)
                        o=exchange(spec)
                        g=polytope(o)
                        other=polytope(o,True)
                        self.assertEqual(g.points,other.points)
                        modes.add(g.simple)
                        t=threshold(g)
                        self.assertEqual(t["status"],"success")
                        c=certificate(o,g,t)
                        self.assertGreaterEqual(verify(c),0)
                        f=frame(o)
                        fast=threshold(g,fast=lambda C:proposal(o,f,C,"smallest"))
                        self.assertEqual(t["bits"],fast["bits"])
                        if name=="missing" and s==2 and lag==1 and not noise:
                            self.assertEqual(t["bits"],Profile(k+3).solve()[0]["bits"])
        self.assertEqual(modes,{True,False})

    def test_corruptions(self):
        o=exchange(Request("missing",3,3,1))
        g=polytope(o)
        c=certificate(o,g,threshold(g))
        self.assertGreater(verify(c),0)
        for key in ("row","dual","x"):
            broken=deepcopy(c)
            broken[key][0]=123456
            with self.assertRaises(ValueError):
                verify(broken)
        bad=deepcopy(c)
        bad["tree"][2][0]=0
        with self.assertRaises(ValueError):
            verify(bad)
        bad=deepcopy(c)
        bad["spec"]["lag"]=2
        with self.assertRaises(ValueError):
            verify(bad)
