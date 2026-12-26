"""Discriminating checks for mixed proof rules and direct price costs."""
from fractions import Fraction as F
from pathlib import Path
from random import Random
from unittest import TestCase
import json

from algofoundry.blend import Blend,max_cover
from algofoundry.completion import alternate
from algofoundry.screen import measure
from algofoundry.train_correction import prepare
from verification.blend import hit
from verification.measurement_model import conflict


class LearningCertificates(TestCase):
    def test_optimal_mixtures(self):
        # Independently split the one-dimensional simplex at every
        # breakpoint. Test endpoints and open intervals separately.
        rng=Random(62120)
        for _ in range(55):
            n=rng.randrange(3,10)
            gains={j:tuple(rng.randrange(-5,6) for _ in range(2)) for j in range(n)}
            ends={F(0),F(1)}
            for a,b in gains.values():
                if a!=b and a*b<=0:
                    ends.add(F(b,b-a))
            ends=sorted(ends)
            points=ends+[(x+y)/2 for x,y in zip(ends,ends[1:])]
            low=min(sum(a*x+b*(1-x)<=0 for a,b in gains.values()) for x in points)
            w,proof=max_cover(2,gains)
            self.assertEqual(sum(a*w[0]+b*w[1]<=0 for a,b in gains.values()),low)
            bad=[]
            for terms in proof["conflicts"]:
                self.assertTrue(all(sum(t*gains[j][k] for j,t in terms)<=0 for k in range(2)))
                bad.append({j for j,t in terms})
            self.assertEqual(hit(bad)+len(proof["forced"]),low)

    def test_strict_boundary(self):
        w,proof=max_cover(2,{0:(1,-1),1:(-1,1),2:(0,0),3:(1,1)})
        self.assertEqual(proof["unresolved"],2)
        self.assertNotEqual(w[0],w[1])
        self.assertEqual(proof["forced"],[2])
        w,p=max_cover(2,{0:(2,-1),1:(-1,2)})
        self.assertEqual(p["unresolved"],0)
        self.assertGreater(min(w),0)

    def test_unsupported_model(self):
        d=json.loads(Path("model/blend.json").read_bytes())
        self.assertEqual(len(Blend.load(d).rows),2)
        d["coefficients"][0][0]+=1
        with self.assertRaisesRegex(ValueError,"proof coefficients"):
            Blend.load(d)
        d["weights"][1][0]=-1
        with self.assertRaisesRegex(ValueError,"invalid mixture"):
            Blend.load(d)

    def test_alternate_response(self):
        a=json.loads(Path("results/measurement-model/proof.json").read_bytes())["direct"]
        sources=json.loads(Path("results/correction-inputs.json").read_bytes())
        for case in a:
            t=prepare(next(r for r in sources if r["key"]==case["task"]))
            obs=measure(t,tuple(map(int,case["path"])))
            values=tuple(F(q,obs.unit) for q in obs.values)
            alt=alternate(values,case["alternative_cost"],t.opt.real*t.gain)
            self.assertEqual(alt,case["alternate"])
            def check(c,bit=None):
                conflict(c,values,t.opt.real*t.gain,obs.limit,bit)
            check(case)
            if case["task"].startswith("cycle"):
                with self.assertRaisesRegex(ValueError,"parity"):
                    check(case,0)
                with self.assertRaisesRegex(ValueError,"infeasible"):
                    alternate(values,case["alternative_cost"]+1,t.opt.real*t.gain)
            else:
                check(case,0)
            with self.assertRaisesRegex(ValueError,"measurement changed"):
                check(dict(case,alternate=alt+[[0,"1"]]))
            self.assertFalse(t.log)
