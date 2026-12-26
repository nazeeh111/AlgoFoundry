"""Small, fully enumerated interpolation grids with coincident scores."""
from fractions import Fraction
from itertools import product
from random import Random
from unittest import TestCase

from algofoundry.frontier import (DIM,INITIAL,SCALE,Outcome,Ranker,candidates,charge,
                                  encode,fit,interpolate,partition,path,propose,Tree)
from algofoundry.train_frontier import direction,rollout,step
from algofoundry.train_correction import prepare
from algofoundry.scan_search import read


class Toy:
    def __init__(self,h,r):
        self.h=h
        self.rows={j:tuple(r.randrange(5) for _ in range(3))+(0,)*(DIM-3)
                   for j in range(2,2<<h)}
        self.leaves={i:r.randrange(12) for i in range(1<<h,2<<h)}
        self.log={}

    def observe(self,i):
        return self.rows[i]

    def price(self,i):
        n=self.leaves[i]
        self.log[i]=Outcome(n<=4,n,n/4)
        return self.log[i]


def model(r):
    def score():
        return tuple(r.randrange(-3,4) for _ in range(2))+(1,)+(0,)*(DIM-3)
    return Ranker(score(),score())


def brute(tree,a,b,x,y,q):
    nodes=[1]
    for k in range(tree.h):
        last=k+1==tree.h
        l,r=(a.finish,b.finish) if last else (a.keep,b.keep)
        t=y if last else x
        coeff=[Fraction((q-t)*u,sum(map(abs,l)))+Fraction(t*v,sum(map(abs,r)))
               for u,v in zip(l[:3],r[:3])]
        def rank(i):
            return sum(c*u for c,u in zip(coeff,tree.rows[i][:3])),i
        nodes=sorted([j for i in nodes for j in [2*i,2*i+1]],key=rank)[:2]
    return tuple(nodes)


class Frontier(TestCase):
    def test_area_order_and_minima(self):
        rng=Random(20261226)
        complex_cells=0
        for k in range(14):
            a,b=model(rng),model(rng)
            top=5+k%4
            trees=[Toy(h,rng) for h in (1,2,3,4,5)]
            prices={k:0 for k in product(range(top+1),repeat=2)}
            for tree in trees:
                reached=set()
                for l,r,u,v,pair in partition(tree,a,b,top):
                    complex_cells+=int(l>0 and u>0)
                    for x,y in product(range(l,r+1),range(u,v+1)):
                        self.assertNotIn((x,y),reached)
                        reached.add((x,y))
                        self.assertEqual(pair,brute(tree,a,b,x,y,top))
                        self.assertEqual(pair,candidates(tree,interpolate(a,b,x,y,top)))
                        c,d=[int(tree.leaves[i]>4) for i in pair]
                        prices[x,y]+=c*(1+d)
                self.assertEqual(reached,set(prices))
                self.assertFalse(tree.log)
            model_out,log=fit(trees,a,b,top)
            value=min(prices.values())
            ties=sorted(p for p in prices if prices[p]==value)
            self.assertEqual((log["loss"],log["count"],log["x"],log["y"]),
                             (value,len(ties),*ties[0]))
            self.assertEqual(model_out,interpolate(a,b,*ties[0],top))
        self.assertGreater(complex_cells,10)

    def test_rollout_prices_and_children(self):
        rng=Random(154708)
        for depth in range(1,9):
            t=Toy(depth,rng)
            w=model(rng)
            trace,rows=rollout(t,w)
            self.assertEqual(len(t.log),2*depth)
            self.assertEqual(len(rows),max(1,6*(depth-1)))
            for row in trace:
                for n,leaf in zip(row["nodes"],row["witness"]):
                    while n<(1<<depth):
                        s=w.finish if n>=1<<(depth-1) else w.keep
                        n=min((2*n,2*n+1),key=lambda j:sum(v*z for v,z in zip(t.rows[j],s)))
                    self.assertEqual(n,leaf)
                    self.assertIn(n,t.log)

    def test_live_weight_update(self):
        rows=read("results/correction-inputs.json")[::90]
        batch=[Tree(prepare(row)) for row in rows]
        examples=[]
        w,log=step([],examples,INITIAL,batch)
        self.assertEqual(Ranker.load(log["chosen"]),w)
        self.assertNotEqual(Ranker.load(log["update"]),INITIAL)
        self.assertEqual(log["certificate"]["loss"],sum(charge(t,candidates(t,w)) for t in batch))
        for sample,t in zip(rows,batch,strict=True):
            problem=prepare(sample)
            proposals=list(propose(problem,w))
            self.assertEqual(len(problem.nodes),2*problem.h-1)
            self.assertEqual(len(problem.log),2-int(proposals[0].success))
            self.assertEqual([p.path for p in proposals],
                             [path(i) for i in candidates(t,w)][:len(proposals)])
            for p in proposals:
                self.assertEqual(p.cost,problem.opt.spec.test(p.row,problem.gain))
            with self.assertRaisesRegex(ValueError,"nonempty"):
                Tree(problem)
        for variant in ("binary","continuous","reverse","pooled"):
            guess,n=direction(examples,variant)
            self.assertEqual(len(guess.keep),DIM)
            if variant=="pooled":
                self.assertEqual(guess.keep,guess.finish)

    def test_clipping_ties_and_zero(self):
        self.assertEqual([encode(z) for z in [-1,0,.25,1,3]],[0,0,SCALE//5,SCALE//2,3*SCALE//4])
        w=tuple(-c for c in INITIAL.keep)
        with self.assertRaisesRegex(ValueError,"zero score"):
            list(partition(Toy(1,Random(9)),INITIAL,Ranker(w,w),4))
        t=Toy(3,Random(87))
        t.rows=dict.fromkeys(t.rows,(0,)*DIM)
        self.assertEqual(list(partition(t,INITIAL,INITIAL,7)),[(0,7,0,7,(8,9))])
        t.leaves[8]=1
        self.assertEqual(charge(t,(8,9)),0)
        self.assertEqual(list(t.log),[8])
