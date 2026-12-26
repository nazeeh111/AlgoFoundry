"""Independent exhaustive comparisons on tiny disjoint task alphabets."""
from collections import Counter
from fractions import Fraction as F
from random import Random
from unittest import TestCase
from algofoundry.closure import closure,cover,densest
from bench.cover_gap import chains


def subsets(labels):
    v=sorted(labels)
    for i in range(1<<len(v)):
        yield frozenset(a for j,a in enumerate(v) if (i>>j)&1)


def utility(req,paid):
    return sum(min(b,sum(q<=paid for seq in r.values() for q in seq)) for b,r in req)


class GroupCover(TestCase):
    def test_flow_and_density(self):
        rng=Random(323)
        for q in range(90):
            n=rng.randrange(1,8)
            opts=list(subsets(range(n)))
            weights=Counter()
            for _ in range(1+q%19):
                weights[rng.choice(opts)]+=rng.randrange(1,21)
            fee=rng.randrange(0,22)
            scale=rng.randrange(1,4)
            def surplus(s):
                return scale*sum(v for t,v in weights.items() if t<=s)-fee*len(s)
            value,bought,payments=closure(weights,fee,scale,proof=True)
            self.assertEqual(value,max(map(surplus,opts)))
            self.assertEqual(surplus(bought),value)
            items=sorted((tuple(sorted(t)),v*scale) for t,v in weights.items())
            incoming=Counter()
            outgoing=Counter()
            for j,a,f in payments:
                self.assertIn(a,items[j][0])
                self.assertGreater(f,0)
                incoming[a]+=f
                outgoing[j]+=f
            self.assertTrue(all(v<=fee for v in incoming.values()))
            self.assertTrue(all(v<=items[j][1] for j,v in outgoing.items()))
            self.assertEqual(scale*sum(weights.values())-sum(incoming.values()),value)
            weights.pop(frozenset(),0)
            if weights:
                best,gain,_=densest(weights)
                self.assertEqual(gain,sum(v for t,v in weights.items() if t<=best))
                self.assertEqual(F(gain,len(best)),max(F(sum(v for t,v in weights.items() if t<=s),len(s))
                                for s in opts if s))

    def test_exact_move_and_harmonic_bound(self):
        rng=Random(792)
        for _ in range(36):
            parts=[set(range(3*j,3*j+3)) for j in range(3)]
            rows=[]
            for _ in range(rng.randrange(1,9)):
                seq={}
                while not seq:
                    for i,alphabet in enumerate(parts):
                        order=rng.sample(sorted(alphabet),rng.randrange(4))
                        if order:
                            seq[i]=[frozenset(order[:j+1]) for j in range(len(order))]
                rows.append((rng.randint(1,sum(map(len,seq.values()))),seq))
            needed=sum(b for b,r in rows)
            optimum=min(len(a) for a in subsets(range(9)) if utility(rows,a)==needed)
            for single in (False,True):
                solution,report=cover(rows,single=single)
                paid=set()
                for i,x,g,left in report["steps"]:
                    score=utility(rows,paid)
                    self.assertTrue(set(x)<=parts[i]-paid)
                    best=max(F(utility(rows,paid|s)-score,len(s)) for part in parts
                             for s in subsets(part-paid) if s and (not single or len(s)==1))
                    self.assertEqual(best,F(g,len(x)))
                    paid.update(x)
                    self.assertEqual(utility(rows,paid),needed-left)
                self.assertEqual(solution,paid)
                self.assertEqual(utility(rows,paid),needed)
                if not single:
                    bound=max(sum(len(r.get(i,())) for _,r in rows) for i in range(3))
                    self.assertLessEqual(len(paid),optimum*sum(F(1,j+1) for j in range(bound)))

    def test_failure_dependencies(self):
        q=lambda *x:frozenset(x)
        self.assertEqual(cover([])[0],set())
        self.assertEqual(cover([(2,{0:[q(3),q(3)]})])[0],{3})
        with self.assertRaisesRegex(ValueError,"shared"):
            cover([(1,{0:[q(3)],1:[q(3)]})])
        with self.assertRaisesRegex(ValueError,"nested"):
            cover([(1,{0:[q(3),q(1)]})])
        with self.assertRaisesRegex(ValueError,"deficit"):
            cover([(2,{0:[q(3)]})])
        # The first two labels jointly earn one unit. A singleton has zero gain.
        self.assertEqual(cover([(1,{0:[q(3,4)]})])[0],{3,4})
        with self.assertRaisesRegex(ValueError,"single-label"):
            cover([(1,{0:[q(3,4)]})],single=True)

    def test_quadratic_separation(self):
        rows=chains(8)
        self.assertEqual(len(cover(rows,single=True)[0]),72)
        paid,report=cover(rows)
        self.assertEqual(len(paid),46)
        self.assertEqual(report["rounds"],2)
