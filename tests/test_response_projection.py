"""Deployment, direct lower witnesses and randomized tests of the rational projection."""
from fractions import Fraction as F
from math import lcm
from pathlib import Path
from random import Random
from unittest import TestCase
import json

from algofoundry.boundary_signal import row
from algofoundry.response_projection import design,deterministic,project,sample
from algofoundry.response_regret import bounds,one,risk
from verification.response_projection import excess,verify,witness


class FixedDraw:
    def __init__(self,pick,total):
        self.pick,self.total=pick,total
    def randrange(self,n):
        if self.total!=n:
            raise AssertionError("wrong sampling denominator")
        return self.pick


class Projection(TestCase):
    def check_law(self,f,I,p,r):
        q=project(f,I,p,r)
        self.assertEqual(risk(f,I,q),excess(f,I,q))
        self.assertLessEqual(excess(f,I,q),r)
        proof=witness(f,I,p,r,q)
        cost=verify(f,I,p,r,q,proof)
        self.assertEqual(cost,sum(abs(p[t]-q[t]) for t in I)/2)
        self.assertEqual(project(f,I,q,r),q)
        return q,cost

    def test_actual_policy_and_hidden_instruments(self):
        policy=json.loads(Path("model/response.json").read_bytes())
        wall=[list(row(i)) for i in range(21)]
        twin=wall.copy()
        twin[19]=[(-10*x)%17 for x in twin[20][:-1]]
        worst=twin.copy()
        worst[7]=[1,0,0,0,0,0,0,1]
        for matrix,expected in ((wall,[2,2,4]),(twin,[2,2,1]),(worst,[4,4,1])):
            for j,cost in enumerate(expected):
                seen=[]
                def inspect(t):
                    seen.append(t)
                    return matrix[t]
                program,proposed,chosen,law=design(matrix[-1],inspect,policy,FixedDraw(j,3))
                self.assertEqual((proposed,chosen,seen),(7,7 if j<2 else 19,[chosen]))
                self.assertEqual({t:v for t,v in law.items() if v},{7:F(2,3),19:F(1,3)})
                self.assertEqual(program.reads,cost)
                program.check(matrix[-1],None if program.time==-1 else matrix[program.time])

    def test_exact_costs(self):
        f,I=bounds(row(20))
        p={t:F(int(t==7)) for t in I}
        for r,expected in [(F(3,2),F(3,4)),(F(7,4),F(13,24)),(2,F(1,3)),(F(5,2),F(1,6)),(3,F(0))]:
            q,cost=self.check_law(f,I,p,r)
            self.assertEqual(cost,expected)
            self.assertEqual(1-q[7],cost)
        with self.assertRaises(ValueError):
            project(f,I,p,F(1499,1000))

    def test_guarantees_and_sparse_support(self):
        f,I=bounds([1,19,1,1,0,1,0,1],11)
        for t in I:
            base={i:F(int(t==i)) for i in I}
            for limit in (F(5,2),3,4):
                self.check_law(f,I,base,limit)
        base={i:F(1,6) for i in I}
        for limit in (F(5,2),F(8,3),F(17,6)):
            self.check_law(f,I,base,limit)

    def test_no_purchase(self):
        policy=json.loads(Path("model/response.json").read_bytes())
        def inspect(t):
            self.fail("opened a row")
        plan,x,y,q=design([19,1],inspect,policy,Random(2),cap=11)
        self.assertEqual((plan.reads,x,y,q),(1,None,None,{}))
        self.assertEqual(deterministic(1,{}),(None,{}))
        self.assertEqual(project(1,{},{},0),{})
        with self.assertRaises(ValueError):
            sample({},Random(4))

    def test_exact_sampler_and_infeasibility(self):
        p={1:F(1,5),2:F(0),3:F(2,15),4:F(1,3),5:F(1,3)}
        n=lcm(*(v.denominator for v in p.values()))
        indices=[sample(p,FixedDraw(i,n)) for i in range(n)]
        for j in p:
            self.assertEqual(F(indices.count(j),n),p[j])
        for bad in (-1,1.0,True):
            with self.assertRaises(ValueError):
                project(1,{},{},bad)

    def test_reject_malformed_certificates(self):
        f,I=bounds(row(20))
        p={t:F(t==7) for t in I}
        q=project(f,I,p,2)
        cert=witness(f,I,p,2,q)
        for suspect in ({},p,dict.fromkeys(I,F(0)),dict.fromkeys(I,F(1)),{**cert,19:F(-1)}):
            with self.assertRaises(ArithmeticError):
                verify(f,I,p,2,q,suspect)
        with self.assertRaises(ArithmeticError):
            verify(f,I,p,2,p,cert)

    def test_rational_distributions(self):
        rng=Random(20101)
        for m in range(1,10):
            for k in range(11):
                f=rng.randrange(3,13)
                lows={t:rng.randint(max(1,f-1-t),f-1) for t in range(1,m+1)}
                I={t:(v,min(f,v+t)) for t,v in lows.items()}
                opt=one(f,I)
                pure,loss=deterministic(f,I)
                self.assertEqual(loss[pure],min(loss.values()))
                for t in I:
                    self.assertEqual(loss[t],excess(f,I,{j:F(int(j==t)) for j in I}))
                counts={t:rng.randrange(0,4) for t in I}
                if not any(counts.values()):
                    counts[1]=1
                base={i:F(n,sum(counts.values())) for i,n in counts.items()}
                high=excess(f,I,base)
                prev=F(1)
                for r in sorted({opt.regret,(opt.regret+high)/2,loss[pure],high}):
                    q,cost=self.check_law(f,I,base,r)
                    self.assertLessEqual(cost,prev)
                    prev=cost
                if opt.regret:
                    with self.assertRaises(ValueError):
                        project(f,I,base,opt.regret*F(99,100))

    def test_selection_and_breakpoints(self):
        from algofoundry.response_projection import _select,_threshold
        rng=Random(745)
        for n in (1,23,25,26,55,99,257,1254):
            for v in (list(range(n)),list(range(n))[::-1],[0]*n,
                      [rng.randrange(-20,40) for _ in range(n)]):
                for k in (0,n//3,n//2,n-1):
                    self.assertEqual(_select(v,k),sorted(v)[k])
                pairs=[(F(x,13),F(1,rng.randint(1,n+1))) for x in v]
                c=_threshold(pairs,F(1,4))
                self.assertEqual(c,F(1,4)+sum(w*max(0,x-c) for x,w in pairs))
                h=_threshold(pairs)
                self.assertLessEqual(sum(w for x,w in pairs if x>h),1)
                if h:
                    self.assertGreaterEqual(sum(w for x,w in pairs if x>=h),1)

    def test_both_groups_at_scale(self):
        rng=Random(117)
        for n in (63,128,321):
            f=n+3
            I={t:(f-t-1,f-1) if t%2 else (f-rng.randint(1,t),f)
               for t in range(1,n+1)}
            low=one(f,I).regret
            for weights in ([rng.randint(0,3) for _ in I],[1]+[0]*(n-1)):
                p={i:F(w,sum(weights)) for i,w in zip(I,weights,strict=True)}
                high=excess(f,I,p)
                for r in (low,(low+high)/2):
                    self.check_law(f,I,p,r)

    def test_zero_after_projection_and_absent_guarantee(self):
        I={k:(2,3) for k in (1,2,3)}
        p={1:F(1,4),2:F(3,4),3:F(0)}
        law,change=self.check_law(3,I,p,F(2,3))
        self.assertEqual(law,dict.fromkeys(I,F(1,3)))
        self.assertEqual(change,F(5,12))
        f,I=bounds([1,19,1,1,0,1,0,1],11)
        law,change=self.check_law(f,I,dict.fromkeys(I,F(1,6)),F(5,2))
        self.assertEqual([i for i in I if not law[i]],[2,3,4])
        self.assertEqual(change,F(1,2))

    def test_exact_endpoints(self):
        from verification.response_guarantees import prices,unpack
        f,I=bounds(row(20))
        q=dict.fromkeys(I,F(0))
        q[19]=F(1,3)-F(1,2**60)
        q[7]=1-q[19]
        zero=dict.fromkeys(I,F(0))
        self.assertEqual(excess(f,I,q),2+F(3,2**60))
        with self.assertRaisesRegex(ArithmeticError,"infeasible"):
            verify(f,I,q,2,q,zero)
        for cost in (1.0,True,F(1)):
            changed={**I,19:(cost,4)}
            with self.assertRaisesRegex(ArithmeticError,"integer price"):
                verify(f,changed,q,2,q,zero)
            with self.assertRaisesRegex(ArithmeticError,"integer price"):
                unpack(f,changed,[],set())
            with self.assertRaisesRegex(ArithmeticError,"integer price"):
                prices(f,[[19,cost,4,37,3]])
        with self.assertRaises(ArithmeticError):
            prices(4.0,[[19,1,4,37,3]])
        with self.assertRaises(ArithmeticError):
            prices(4,[[19,1,4.0,37,3]])
