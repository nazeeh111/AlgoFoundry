"""Proof-carrying readouts, including examples where inference must abstain."""
from dataclasses import asdict,replace
from fractions import Fraction as F
from itertools import product
from random import Random
from unittest import TestCase
from unittest.mock import patch

from algofoundry.convex import compile_bounds,SENSORS,SMALL,readings
from algofoundry.screen import Gate,Input,canonical,measure,secants,train
from algofoundry.train_correction import prepare,read
from bench.screen import discovery
from verification.convex import check_program


class ConvexScreenTests(TestCase):
    def test_compilation(self):
        result=compile_bounds(SENSORS,100)
        self.assertEqual(check_program(asdict(result)),dict(knots=19,hidden=6,generators=28,
                          upper=12,consistency=10,lower=6))
        self.assertEqual(set(secants())-set(canonical()),set())
        short=compile_bounds([SENSORS[i] for i in SMALL],100)
        self.assertEqual((len(short.relations),len(short.bounds())),(4,2))
        with self.assertRaisesRegex(ValueError,"not all"):
            check_program(asdict(replace(short,relations=short.relations[:-1])),strict=False)
        with self.assertRaisesRegex(ValueError,"redundant"):
            compile_bounds([(-1,1),(1,1),(0,0)],-1)
        with self.assertRaisesRegex(ValueError,"invalid positions"):
            check_program(dict(probes=[(0,False)],target=1),strict=False)

    def test_observations(self):
        rng=Random(63037)
        p=compile_bounds(SENSORS,100)
        gate=Gate(p.bounds())
        small=Gate(secants())
        for _ in range(240):
            n=rng.randrange(1,12)
            x=[rng.randrange(-15,16) for _ in range(n)]
            e=[rng.randrange(-35,36) for _ in x]
            w=[1+rng.randrange(12) for _ in x]
            def value(j):
                return sum(d*abs(100*a+j*b) for a,b,d in zip(x,e,w,strict=True))
            u=readings(x,e,w)
            self.assertEqual(u,tuple((value(i)+value(j))//2 for i,j in SENSORS))
            low,high=p.interval(u)
            actual=value(100)
            self.assertLessEqual(low,actual)
            self.assertLessEqual(actual,high)
            for threshold in [actual//100-1,actual//100,rng.randrange(80)]:
                item=Input(u,100,threshold)
                decided=gate.evaluate(item)[0]
                if decided is not None:
                    self.assertEqual(decided,actual<=threshold*100)
                if small.evaluate(item)[0] is not None:
                    self.assertIsNotNone(decided)
        with self.assertRaisesRegex(ValueError,"direct endpoint"):
            readings([1],[2],[3],[(100,100)])
        with self.assertRaisesRegex(ValueError,"inconsistent"):
            p.interval([1]+[0]*11)

    def test_general_menus(self):
        rng=Random(207)
        count=0
        for _ in range(100):
            sites=sorted(rng.sample(range(-20,21),rng.randrange(4,10)))
            target=sites.pop()
            obs=rng.sample([(a,b) for a in sites for b in sites if a<=b],rng.randrange(2,len(sites)+1))
            try:
                p=compile_bounds(obs,target)
            except ValueError as exc:
                self.assertIn("redundant",str(exc))
                continue
            check_program(asdict(p),strict=False)
            low,high=p.interval([F(a*a+b*b,2) for a,b in obs])
            self.assertTrue(low is None or low<=target**2)
            self.assertTrue(high is None or high>=target**2)
            count+=1
        self.assertGreater(count,50)

    def test_measured_before_pricing(self):
        rows=read("results/correction-inputs.json")
        experience=[]
        for k in (0,21,198,240,350,404,461,587):
            t=prepare(rows[k])
            for p in product((0,1),repeat=t.h):
                with patch.object(t,"submit",side_effect=AssertionError):
                    u=measure(t,p)
                obj=t.submit(p)
                self.assertEqual(obj.cost<=u.limit,obj.success)
                experience.append((u,obj.cost))
        gate,info=train(experience,2)
        self.assertEqual(len(gate.rows),4)
        self.assertEqual(Gate.load(gate.export()),gate)
        self.assertEqual(info["unresolved"],sum(gate.evaluate(x)[0] is None for x,y in experience))
        with self.assertRaisesRegex(ValueError,"valid readout"):
            Gate(((1,)*13,))

    def test_replay_identical(self):
        rows=read("results/correction-inputs.json")
        example=[rows[i] for i in (0,8,56,210,268,495,589,631)]
        raw,_=discovery(example,None)
        proof,_=discovery(example,Gate(canonical()))
        self.assertGreater(raw["priced"],proof["priced"])
        for k in ("fits","history","closure","paths"):
            self.assertEqual(raw[k],proof[k])
