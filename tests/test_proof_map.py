"""Adversarial small libraries and measured optical examples."""
from fractions import Fraction as F
from itertools import permutations,product
from random import Random
from unittest import TestCase

from algofoundry.balance import Monitor,instance,parameters,physical,rounded
from algofoundry.dispatch import Q,lookup,thresholds
from algofoundry.proof_map import compile_map,resolve
from algofoundry.positive import axes,caps,menu,rules,run
from algofoundry.query_order import Plan,teach
from algofoundry.response_solver import real
from algofoundry.scan_search import read
from algofoundry.two_attempts import Task


def brute(values,active,masks,permit):
    """All fixed orders, prefix lengths, tested variables, gaps and suffixes."""
    d=len(values[0])
    hit=[{masks[i] for i in u if i in permit} for u in active]
    def score(row,order):
        m=0
        for j,v in enumerate(order,1):
            m|=1<<v
            if any(s&m==s for s in row):
                return j
        return d
    best=d*len(values)
    for seq in permutations(range(d)):
        for length in range(1,d+1):
            for key in seq[:length]:
                for cut in set(row[key] for row in values):
                    lo=hi=10**6
                    for end in permutations(seq[length:]):
                        order=seq[:length]+end
                        left=sum(score(s,order) for x,s in zip(values,hit) if x[key]<=cut)
                        right=sum(score(s,order) for x,s in zip(values,hit) if x[key]>cut)
                        lo=min(lo,left)
                        hi=min(hi,right)
                    best=min(best,lo+hi)
    return best


class ChangeTests(TestCase):
    def test_all_libraries(self):
        rng=Random(21501)
        for count in range(4):
            masks=[3,5,6,4,1,2]
            values=[tuple(rng.randrange(-2,4) for i in range(3)) for _ in range(9)]
            active=[{i for i in range(len(masks)) if rng.randrange(4)==0} for _ in values]
            table=compile_map(values,active,masks,{0,1})
            for bits in range(16):
                selected={i+2 for i in range(4) if bits>>i&1}
                permit={0,1}|selected
                data=[(v,[masks[j] for j in r if j in permit]) for v,r in zip(values,active)]
                loss,w=resolve(table,selected)
                self.assertEqual(loss,brute(values,active,masks,permit))
                self.assertEqual(w.export(),teach(data)["adaptive"])

    def test_joint_and_duplicate_proofs(self):
        # Two rules can fire at the same read. Deleting just one has
        # no effect. Their joint deletion must still be considered.
        table=compile_map([(0,1,2),(2,1,0)],[{0,1},{0,1}],[1,1],[])
        self.assertEqual(resolve(table,{0,1})[0],2)
        self.assertEqual(resolve(table,{0})[0],2)
        self.assertEqual(resolve(table,{1})[0],2)
        self.assertEqual(resolve(table,set())[0],6)
        with self.assertRaises(ValueError):
            resolve(table,{3})

    def test_physically_realisable_second_change(self):
        actor=Plan.load(read("model/read-order.json"))
        m,r,mu,b=parameters(3,11)
        problem=Task(real(instance(3,11))[0],11)
        meter=Monitor()
        for p in product(range(2),repeat=3):
            i=sum(p)
            z=physical(3,11,i)
            fetch=lookup(problem,p)
            for j,v in enumerate(z):
                self.assertLessEqual(abs(Q*v-fetch(j)),F(1,2))
            a,n,_=actor.infer(fetch,thresholds(mu,b))
            meter.accept(a,n)
            self.assertEqual(a,i<2)
            self.assertEqual(problem.submit(p).cost,mu+(m-1)*i)
        self.assertEqual((meter.paid,meter.floor),(16,20))

    def test_price_boundary(self):
        w=Plan.load(read("model/read-order.json"))
        for h in (61,63,65,67):
            m,r,mu,b=parameters(h,11)
            values=rounded(h,11,h//2)
            self.assertEqual(w.infer(values.__getitem__,thresholds(mu,b))[:2],(True,2+int(h>63)))
        t=Monitor()
        for args in ((None,1),(None,3),(1,2),(False,13)):
            with self.assertRaises(ValueError):
                t.accept(*args)

    def test_projected_rules_and_meter_assumptions(self):
        self.assertEqual(len(rules()),64)
        self.assertEqual(len(menu()),161)
        for row in rules():
            for v in axes():
                self.assertGreaterEqual(sum(i*j for i,j in zip(row,v)),0)
        plan=Plan((11,*range(11)),None,None,(),())
        mu,b=F(5),F(10)
        seen=[]
        def read_one(i):
            self.assertEqual(i,11)
            seen.append(i)
            return 0
        value,n,_=run(plan,read_one,caps(mu,b,menu()))
        self.assertEqual((value,n,seen),(True,1,[11]))
        with self.assertRaises(ValueError):
            Monitor().accept(value,n)


class Mixtures(TestCase):
    def test_weighted_response_exceeds_16_bit(self):
        from algofoundry.proof_game import response
        from algofoundry.query_order import charge
        values=[(0,1,2),(1,1,3),(2,1,4),(3,8,0)]
        witness=[{0,1},{1,3},{2},{0,3}]
        masks=[1,4,2,3]
        scenarios=[(21000,{0,1,2}),(17000,{1,2,3})]
        answer=response(values,witness,masks,scenarios)
        self.assertGreater(answer["total"],65535)
        plan=Plan.load(answer["policy"])
        def loss(w):
            return sum(mass*charge(w,x,[masks[i] for i in h&s]) for (mass,s),(x,h)
                       in product(scenarios,zip(values,witness)))
        best=10**9
        for k in range(3):
            tails=list(permutations([i for i in range(3) if i!=k]))
            for a,b,t in product(tails,tails,range(-1,10)):
                best=min(best,loss(Plan((k,),k,t,a,b)))
        self.assertEqual(answer["total"],loss(plan))
        self.assertEqual(best,loss(plan))

    def test_envelope_coincident_and_boundary(self):
        from algofoundry.proof_game import line_game
        self.assertEqual(line_game([(30,0),(0,1030),(0,499)]),(F(1545,53),F(3,106)))
        self.assertEqual(line_game([(0,-5),(0,-5)]),(-5,1))
        self.assertEqual(line_game([(5,5),(0,0)]),(5,0))

    def test_counterexample_to_old_lower_bound(self):
        charge=0
        first=Plan((11,3,0,1,2,4,5,6,7,8,9,10),None,None,(),())
        _,_,mu,b=parameters(1,11)
        costs=caps(mu,b,menu())
        for k in (0,1):
            value,n,_=run(first,rounded(1,11,k).__getitem__,costs)
            self.assertEqual((value,n),(k==0,k+1))
            charge+=n
        self.assertEqual(charge,3)
