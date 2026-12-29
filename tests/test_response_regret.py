"""Worst-case claims, including the single-step guarantee and the hidden shortcut."""
from dataclasses import replace
from fractions import Fraction as F
from itertools import product
from random import Random
from unittest import TestCase

from algofoundry.boundary_signal import row
from algofoundry.response_regret import bounds,completion,one,risk,verify


def enumerate_prices(matrix,cap):
    """Evaluate actual program supports. No compiler, lower bounds or inverses."""
    x=matrix[-1]
    moduli=[p for p in range(3,cap+1) if p==4 or all(p%d for d in range(2,p))]
    base=min(sum(v%p!=0 for v in x) for p in moduli)
    costs=[]
    for r in matrix[:-1]:
        best=base
        for p in moduli:
            for u in range(1,p):
                if any((h*u-b)%p==0 for h in [-2,-1,1,2] for b in range(-2,3)):
                    continue
                best=min(best,sum((u*v+(r[i] if i<len(r) else 0))%p!=0 for i,v in enumerate(x)))
        costs.append(best)
    return costs[0],[min(costs[0],v) for v in costs]


class Minimax(TestCase):
    def test_boundary(self):
        free,intervals=bounds(row(20))
        self.assertEqual(free,4)
        self.assertEqual(len(intervals),14)
        game=one(free,intervals)
        self.assertEqual(game.regret,F(3,2))
        self.assertEqual({k:p for k,p in game.policy.items() if p},{7:F(1,4),18:F(1,4),19:F(1,2)})
        deterministic={j:risk(free,intervals,{k:F(int(k==j)) for k in intervals}) for j in intervals}
        self.assertEqual(min(deterministic.values()),2)
        self.assertEqual(deterministic[7],3)
        self.assertEqual(deterministic[19],2)

    def test_forced_saving(self):
        x=[1,19,1,1]
        free,intervals=bounds(x,11)
        self.assertEqual((free,intervals),(4,{1:(2,3),2:(2,4)}))
        answer=one(free,intervals)
        self.assertEqual(answer.policy,{1:F(2,3),2:F(1,3)})
        self.assertEqual(answer.regret,F(2,3))
        for a,b in product((2,3),(2,3,4)):
            m=completion(x,{1:a,2:b},11)
            self.assertEqual(enumerate_prices(m,11),(4,[4,a,b]))

    def test_unchanged_step_seven(self):
        wall=[list(row(i)) for i in range(21)]
        _,old=enumerate_prices(wall,59)
        self.assertEqual((old[7],old[18],old[19],min(old)),(2,4,4,2))
        law=one(*bounds(wall[-1])).policy
        self.assertEqual(sum(q*old[t] for t,q in law.items()),F(7,2))
        twin=list(wall)
        twin[19]=[(-10*v)%17 for v in wall[-1][:20]]
        self.assertEqual(twin[19][-1],1)
        self.assertEqual([j for j in range(21) if wall[j]!=twin[j]],[19])
        _,new=enumerate_prices(twin,59)
        self.assertEqual((new[7],new[19],min(new)),(2,1,1))
        twin[7]=[1]+[0]*6+[1]
        _,new=enumerate_prices(twin,59)
        self.assertEqual((new[7],new[19],min(new)),(4,1,1))

    def test_free_time_zero_convention(self):
        from algofoundry.response_search import search,FEATURES
        x=[19,1]
        base={"features":list(FEATURES),"weights":[0]*47,"scale":10000}
        result,paid=search(x,lambda t:[1],base,budget=0,cap=11)
        self.assertEqual((result.reads,paid),(2,[]))
        self.assertEqual(bounds(x,11),(1,{}))
        self.assertEqual(enumerate_prices([[1],x],11),(1,[1]))

    def test_dual_lower_endpoint(self):
        free,ranges=bounds([1,19,1,1,0,1,0,1],11)
        self.assertEqual(free,6)
        self.assertEqual(list(ranges.values()),[(4,5),(4,6),(3,6),(3,6),(2,6),(2,6)])
        game=one(free,ranges)
        self.assertEqual(game.regret,F(5,2))
        self.assertEqual([game.policy[t] for t in ranges],[F(i,4) for i in (2,0,0,0,1,1)])
        self.assertEqual([game.adversary[t] for t in ranges],[F(i,12) for i in (0,0,4,2,3,3)])
        cases=list(product(*(range(lo,hi+1) for lo,hi in ranges.values())))
        self.assertEqual(len(cases),2400)
        self.assertEqual(max(2*x[0]+x[4]+x[5]-4*min(x) for x in cases),10)

    def test_rectangular(self):
        rng=Random(573)
        for cap in (11,13,17):
            for n in range(2,10):
                x=[rng.randrange(-45,46) for _ in range(n)]+[1]
                free,I=bounds(x,cap)
                for choice in [0,1,None]:
                    requested={t:rng.randint(*v) if choice is None else v[choice] for t,v in I.items()}
                    m=completion(x,requested,cap)
                    self.assertEqual(m[-1],x)
                    self.assertTrue(all(len(r)==t+1 and r[-1]==1 for t,r in enumerate(m)))
                    f,actual=enumerate_prices(m,cap)
                    self.assertEqual(f,free)
                    self.assertEqual(actual,[requested.get(t,free) for t in range(n)])

    def test_direct_game_enumeration(self):
        # Include singleton options, different guaranteed gains and a null game.
        examples=[{}, {2:(1,5)},{1:(3,4),2:(3,5)},
                  {1:(3,4),2:(3,5),3:(2,5),4:(1,5)},
                  {1:(3,4),2:(2,4),3:(1,4),4:(1,5),5:(4,5)}]
        for intervals in examples:
            g=one(5,intervals)
            if not intervals:
                self.assertEqual(g.regret,0)
                continue
            costs=[range(a,b+1) for a,b in intervals.values()]
            scenarios=list(product(*costs))
            v=max(sum(g.policy[j]*(x-min(s)) for j,x in zip(intervals,s,strict=True)) for s in scenarios)
            self.assertEqual(g.regret,v)
            self.assertEqual(g.regret,risk(5,intervals,g.policy))
            for j in intervals:
                expected=F(0)
                for k,mass in g.adversary.items():
                    table={i:v[int(i!=k)] for i,v in intervals.items()}
                    expected+=mass*(table[j]-min(table.values()))
                self.assertGreaterEqual(expected,g.regret)

    def test_perturbations(self):
        I={1:(2,3),2:(2,4)}
        g=one(4,I)
        for h in (replace(g,regret=F(1)),replace(g,policy=g.adversary),
                  replace(g,adversary=g.policy),replace(g,policy={1:F(-1),2:F(2)})):
            with self.assertRaises(ValueError):
                verify(4,I,h)
        for query in ({1:4},{2:1},{3:3},{True:2},{1:2.5}):
            with self.assertRaises(ValueError):
                completion([1,19,1,1],query,11)

    def test_varied_widths(self):
        rng=Random(21)
        for f in range(3,18):
            for size in range(1,20):
                lows={t:rng.randint(max(1,f-1-t),f-1) for t in range(1,size+1)}
                I={t:(v,min(f,t+v)) for t,v in lows.items()}
                answer=one(f,I)
                self.assertEqual(risk(f,I,answer.policy),answer.regret)
