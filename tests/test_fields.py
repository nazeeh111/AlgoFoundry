"""Small non-panel fixtures. No scored instrument is generated in these tests."""
from copy import deepcopy
from fractions import Fraction as F
from random import Random
from unittest import TestCase
import json

from algofoundry.fields import Field,suite
from algofoundry.incident import Hull, Prepared, bounds
from algofoundry.precision_search import search, prepare_problem, forecast, volume
from algofoundry.round_space import interval
from algofoundry.scan_search import read
from algofoundry.two_attempts import Task, Policy
from verification.fields import regenerate,verify,measure,system
from verification.correction import task_proof


class FieldTests(TestCase):
    def test_instruments(self):
        rows=list(suite("fixtures",fixture=True))
        self.assertEqual(len(rows),24)
        policy=Policy.load(read("model/correction.json"))
        for data in rows:
            spec=Field.parse(data["spec"])
            measured=json.loads(json.dumps(data["spec"]))
            self.assertEqual(measured,regenerate("fixtures",data["key"],fixture=True))
            inputs=tuple((i+1)**2-7 for i in range(spec.rank))
            self.assertEqual(list(spec.measure(inputs)),measure(measured,inputs))
            M,y,b,cols=system(measured)
            self.assertEqual(list(spec.base),b)
            self.assertEqual(list(map(list,spec.columns)),cols)
            opt,root=prepare_problem(data["spec"])
            ans=search(opt,root,policy)
            self.assertEqual(verify(ans["proof"]),verify(search(opt,root,policy,share=False)["proof"]))
            wrong=deepcopy(ans["proof"])
            wrong["x"]=list(wrong["x"])
            wrong["x"][0]+=1
            with self.assertRaises(ValueError):
                verify(wrong)
            wrong=deepcopy(ans["proof"])
            wrong["dual"][0]="10000000000"
            with self.assertRaises(ValueError):
                verify(wrong)
            if ans["proof"]["bits"]:
                wrong=deepcopy(ans["proof"])
                wrong["tree"][1][0]=0
                with self.assertRaises(ValueError):
                    verify(wrong)

    def test_archive(self):
        rows=read("results/correction-inputs.json")
        policy=Policy.load(read("model/correction.json"))
        for j in (0,24,52,88,105,200,240,304,360,380,407,458,474,502,597,625):
            opt,root=prepare_problem(rows[j]["spec"])
            h=Hull.make(opt)
            self.assertEqual(h.volume,volume(opt))
            b=forecast(opt.spec.size,h.volume)
            self.assertGreaterEqual(h.volume*(1<<(b*opt.spec.size)),1)
            if b:
                self.assertLess(h.volume*(1<<((b-1)*opt.spec.size)),1)
            t=Task(opt,b)
            prepared=Prepared(opt,b,h)
            self.assertEqual(list(t.propose(policy)),list(prepared.propose(policy)))
            s=search(opt,root,policy)
            self.assertEqual(s,search(opt,root,policy,share=False))
            self.assertEqual(s["proof"]["bits"],rows[j]["bits"])
            self.assertGreaterEqual(task_proof(s["proof"])[0],0)
            self.assertEqual(search(opt,root,start=0)["proof"]["bits"],rows[j]["bits"])

    def test_hinge_intersections(self):
        rng=Random(8202)
        for _ in range(300):
            n=rng.randint(3,13)
            w=[rng.randrange(1,6) for _ in range(n)]
            row=[rng.randrange(-8,9) for _ in range(n-1)]+[0]
            direction=[rng.randrange(-5,6) for _ in range(n-1)]+[1000]
            # A sufficiently large final channel gives an optimum at zero.
            amount=F(rng.randint(1,300000),rng.randint(1,99))
            baseline=sum(a*abs(x) for x,a in zip(row,w))
            self.assertEqual(bounds(row,direction,w,amount),
                             interval(row,direction,w,baseline+amount))
        self.assertEqual(bounds([1,0],[1,1],[1,1],F(1)),(F(-3,2),F(1,2)))

    def test_caps(self):
        row=read("results/correction-inputs.json")[0]
        o,r=prepare_problem(row["spec"])
        c=search(o,r,cap=0)
        self.assertEqual((c["status"],c["proof"]),("cap",None))
        self.assertEqual(search(o,r,max_depth=1)["status"],"precision")
        with self.assertRaises(ValueError):
            next(suite("fixtures"))
