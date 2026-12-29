"""Physical read counts, adversarial trajectories and learned calibration."""
from itertools import product
from pathlib import Path
from unittest import TestCase
import json

from algofoundry.weighted_edge import (book,discover,forward,omit_origin,prepare,
                                       replay_medium,AMPLITUDES)
from algofoundry.response_search import compile_program
from algofoundry.routed import build,checked,signatures
from verification.response_oracle import archive
from verification.weighted_edge import (accepted_scales,certify,compare_all_pairs,
                                        inverse,place,reconstruct,simulate,trajectory)


class WeightedEdge(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.search=json.loads(Path("model/response.json").read_bytes())
        cls.variants=archive("results/routed/training.zlib")["policies"]
        cls.local=cls.variants["final"]

    def test_trained_pipeline(self):
        old,new,trace=discover(43,self.search,self.local)
        self.assertEqual(trace,[(43,(3,43,32),3)])
        self.assertEqual(old.taps,((0,18),(84,13),(86,32)))
        self.assertEqual(new.taps,((84,13),(86,32)))
        for j in range(4):
            z,y=trajectory(43,(2,2,9),j)
            who=next(i for i,v in enumerate(y[-1]) if v)
            reads=[]
            def observed(i):
                if i not in (84,86) or i in reads:
                    self.fail("unpaid or repeated read")
                reads.append(i)
                return z[i]
            self.assertEqual(new.select(observed),who)
            self.assertEqual(reads,[84,86])
            self.assertEqual(old.select(z.__getitem__),who)
            self.assertEqual(prepare(43,self.local).select(z.__getitem__),who)
        self.assertEqual(prepare(43,self.local).taps,((84,-9),(86,1)))

    def test_replay_intervention(self):
        p=29
        medium=replay_medium(p)
        self.assertEqual(medium,(2,4,7))
        old,new,trace=discover(p,self.search,self.local,medium)
        self.assertEqual(trace,[(29,(3,29,24),3)])
        self.assertEqual(old.taps,((0,28),(56,6),(58,24)))
        self.assertEqual(new.taps,((56,6),(58,24)))
        z,y=trajectory(p,medium,1)
        self.assertEqual([y[t][0] for t in (0,29,58)],[2,1,1])
        sample=new.measure(z.__getitem__)
        self.assertEqual(sample,(27,0,0))
        self.assertEqual(new.decoder.select(sample),0)
        sets=book(29,(24,1,1))
        s=signatures(sets)
        self.assertEqual((s[27],s[0]),(212,65))
        replay=build(self.local,sets.__getitem__)
        omitted=build(self.variants["no_replay"],sets.__getitem__)
        self.assertEqual([replay.table[t] for t in sample],[-5,-6,-6])
        self.assertEqual([omitted.table[t] for t in sample],[-5,-4,-4])
        for label in ("no_replay","final_alone"):
            with self.assertRaisesRegex(ValueError,"failed comparison"):
                omit_origin(old,forward(58,medium),forward(29,medium),self.variants[label])
        for label in ("pooled","three","final"):
            self.assertEqual(checked(self.variants[label],sets).select(sample),0)

    def test_deletion_can_fail(self):
        # A programmer cannot simply delete the first coefficient of any candidate.
        # At p=11 the last contribution is 3, the middle one 1 and origin -3.
        prior=compile_program([8,0,1],11,1,3,[1,1])
        self.assertEqual(prior.taps[0],(0,3))
        self.assertIsNone(omit_origin(prior,[8,0,1],[1,1],self.local))
        with self.assertRaises(ValueError):
            omit_origin(prior,[9,0,1],[1,1],self.local)
        with self.assertRaises(ValueError):
            omit_origin(prior,[8,0,1],[2,1],self.local)
        exact=compile_program([1,1],11)
        self.assertIsNone(omit_origin(exact,[1,1],None,self.local))

    def test_radial_fails_at_every_scale(self):
        roles,observed=certify(43,(1,-4,-14))
        self.assertFalse(accepted_scales(43,observed))
        self.assertEqual(observed[(1,35,29)],0)
        self.assertEqual(prepare(43,self.local).decoder.select((1,35,29)),0)
        self.assertGreater(len(accepted_scales(29,certify(29,(24,1,1))[1])),0)

    def test_every_competing_pair_at_43(self):
        p=43
        matrix=inverse(p)
        count=0
        for i,row in enumerate(matrix[:-1]):
            for multiplier in range(1,p):
                v=[(a+multiplier*b)%p for a,b in
                   zip(matrix[-1],row+[0]*(86-i),strict=True)]
                self.assertEqual(v[-1],1)
                if (i,multiplier)==(84,34):
                    self.assertEqual([(j,x) for j,x in enumerate(v) if x],[(0,29),(43,39),(86,1)])
                    continue
                m=sum(bool(x) for x in v[:-1])
                self.assertGreaterEqual(m,43)
                count+=1
        self.assertEqual(count,3611)
        self.assertEqual(compare_all_pairs(p),(43,41,18))

    def test_unrestricted_witness(self):
        for p in (43,61):
            n=2*p
            for target in (0,1):
                state=[place(3,target,3**i*(1,-1,0)[i%3]) for i in range(n+1)]
                seen=simulate(state,(2,2,9))
                self.assertEqual(state[-1],(0,0,0))
                self.assertEqual(seen,[place(3,target,(-1)**i) for i in range(n+1)])
                self.assertEqual(prepare(p,self.local).select(state.__getitem__),target)
        n=86
        # No earlier site depends on the final pulse.
        base=[place(3,0,1)]*n
        x,y=[reconstruct(base+[place(3,i,1)],(2,2,9)) for i in (0,1)]
        self.assertEqual(x[:-1],y[:-1])

    def test_analytical_extension_and_limits(self):
        self.assertEqual(discover(47,self.search,self.local)[2][0][0],0)
        self.assertIsNone(discover(47,self.search,self.local)[1])
        for p in (41,43,47,199,251,1009):
            plan=prepare(p,self.local)
            self.assertEqual(plan.taps,((2*p-2,-9),(2*p,1)))
            for v in product(AMPLITUDES,repeat=3):
                taps={2*p:(v[0],-4*v[1],-14*v[2]),2*p-2:(0,0,0)}
                self.assertEqual(plan.select(taps.__getitem__),0)
        for p in (True,31,39,45,43.0):
            with self.assertRaises(ValueError):
                prepare(p,self.local)
        for z in ((1,2),(1,False,3),(1.0,0,0)):
            with self.assertRaises(ValueError):
                prepare(43,self.local).measure(lambda i:z)
