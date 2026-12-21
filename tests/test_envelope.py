"""Attack the exact arithmetic, order restrictions, and tightness claims."""
from copy import deepcopy
from fractions import Fraction as F
from itertools import permutations,product
from math import factorial
from unittest import TestCase
import json

from algofoundry.envelope import Envelope,bits
from algofoundry.envelope_fast import RULES,construct
from algofoundry.round_space import Request,exchange
from algofoundry.rounding import frame
from algofoundry.round_model import Actor
from algofoundry.round_exact import solve
from bench.envelope import trial
from verification.envelope import bareiss,verify,optimum
from verification.round_oracle import measure


class EnvelopeTests(TestCase):
    def test_power_thresholds(self):
        for a in range(60):
            x=1<<a
            for delta in (F(-1,200),F(0),F(1,200)):
                t=a+int(delta>0)
                self.assertEqual(bits(x+delta),t)
                self.assertEqual(bits((x+delta)**2,True),t)
        with self.assertRaises(ValueError):
            bits(F(0))

    def test_independent_determinants(self):
        self.assertEqual(bareiss([[0,1],[3,1]]),-3)
        self.assertEqual(bareiss([[0,1,4],[0,3,2],[5,0,-1]]),-50)
        self.assertEqual(bareiss([[1,0,1],[4,1,1],[2,0,2]]),0)
        self.assertEqual(bareiss([]),1)

    def test_exact_optimization(self):
        for size in range(1,5):
            for mode,lag in (("change",1),("missing",size),("derivative",0),("block",0)):
                spec=Request(mode,3,size,lag,tuple(1+(i*7)%5 for i in range(4+size)))
                e=Envelope.from_optimum(exchange(spec))
                plan,stats=e.optimal()
                ref,proof=optimum(e.forward,e.prices)
                self.assertEqual(ref,plan.required)
                self.assertEqual(proof,dict(stats,lower_power=str(stats["lower_power"])))
                for name in RULES:
                    cheaper=construct(e,name)
                    self.assertGreaterEqual(cheaper.required,ref)
                    for C in (1<<bits(cheaper.required),1+(1<<bits(cheaper.required))):
                        self.assertTrue(e.apply(cheaper,C)["success"])
                # No use of the determinant formula in this finite lower test.
                # For dimension two, prices change slope when a sample vanishes.
                if size==2:
                    candidates=[]
                    for j in (0,1):
                        for row in e.forward:
                            if row[1-j]:
                                v=[F(1),F(1)]
                                v[1-j]=F(-row[j],row[1-j])
                                w=[F(j==1),F(j==0)]
                                candidates.append(e.assemble((j,1-j),(tuple(v),tuple(w))).required)
                    self.assertEqual(min(candidates),ref)

    def test_exhaustive_orders(self):
        for mode,lag in (("missing",2),("forecast",0),("change",3)):
            spec=Request(mode,3,5,lag)
            opt=exchange(spec)
            e=Envelope.from_optimum(opt)
            doc=solve(spec)
            valid,outcomes=measure(doc)
            self.assertEqual(valid["orders"],factorial(5))
            successes=0
            for depth in [doc["bits"],bits(e.every_squared(),True)]:
                C=1<<depth
                start=frame(opt).at_gain(C)
                for order in permutations(range(5)):
                    m=start
                    u=[None]*5
                    for j in order:
                        u[j],m=m.take(m.labels.index(j))
                    value=spec.test(spec.construct(u,C),C)
                    if depth==doc["bits"]:
                        successes+=value<=opt.limit*C
                        self.assertEqual(outcomes[tuple(u)],value)
                    if C*C>=e.every_squared():
                        self.assertLessEqual(value,opt.limit*C)
                if depth==doc["bits"]:
                    self.assertEqual(successes,valid["valid"])
                    successes=0

    def test_forged_feedback(self):
        spec=Request("missing",4,4,1)
        result,_=trial(spec,Actor.load(),solve(spec)["bits"])
        record=json.loads(json.dumps(dict(result,minimum=solve(spec)["bits"])))
        self.assertEqual(verify(record,True),14)
        j=record["methods"]["optimal"]["order"][0]
        for path,delta in [
            (("geometry","dual",0),"100"),
            (("geometry","positive",1),"4"),
            (("methods","optimal","lifts",1,j),"1"),
            (("methods","optimal","required"),"0"),
            (("methods","every","squared"),"3/7"),
            (("methods","every","bits"),0),
            (("methods","cube-savings","failed_corners"),[]),
            (("methods","cube-box","x",0),12345678),
            (("methods","savings","cost"),0),
            (("tight","largest","coords",1),12345678),
            (("table","directions"),0)]:
            bad=deepcopy(record)
            d=bad
            for key in path[:-1]:
                d=d[key]
            self.assertNotEqual(d[path[-1]],delta)
            d[path[-1]]=delta
            with self.assertRaises(ValueError,msg=str(path)):
                verify(bad,True)
