"""Compare the order learner with literal program enumeration on small tasks."""
from itertools import permutations
from pathlib import Path
from random import Random
from unittest import TestCase
import json

from algofoundry.query_order import Plan,charge,proofs,teach
from algofoundry.dispatch import thresholds
from algofoundry.readout import Q,readings


def exhaustive(examples):
    n=len(examples[0][0])
    schedules=list(permutations(range(n)))
    def stop(order,successes):
        for j in range(1,n+1):
            if any(all(i in order[:j] for i in range(n) if p>>i&1) for p in successes):
                return j
        return n
    costs={x:[stop(x,s) for _,s in examples] for x in schedules}
    fixed=min(map(sum,costs.values()))
    cuts=[]
    for i in range(n):
        values=sorted(set(x[i] for x,_ in examples))
        best=None
        for u,v in zip(values,values[1:]):
            for first in schedules:
                for second in schedules:
                    end=first.index(i)+1
                    # A test must still have an unread suffix.
                    if end==n or first[:end]!=second[:end]:
                        continue
                    bill=sum(costs[first if x[i]<=u else second][k]
                             for k,(x,_) in enumerate(examples))
                    best=min(best or bill,bill)
        cuts.append([i,len(values)-1,best])
    return [fixed,min([fixed]+[w[-1] for w in cuts if w[-1]])],cuts


class ReadOrder(TestCase):
    def test_small_ties_and_empty_answers(self):
        rng=Random(8142)
        for n in (2,3,4):
            for _ in range(6):
                rows=[(tuple(rng.randint(-2,1) for _ in range(n)),
                       tuple(rng.randrange(1,1<<n) for _ in range(rng.randrange(4))))
                      for _ in range(11)]
                expected,totals=exhaustive(rows)
                got=teach(rows)
                self.assertEqual(expected,got["reads"])
                self.assertEqual(totals,got["by_test"])
                self.assertEqual(got["queries"],sum(not s for _,s in rows))
                w=Plan.load(got["adaptive"])
                self.assertEqual(sum(charge(w,*e) for e in rows),expected[-1])
        self.assertIsNone(teach([((1,2),()),((1,2),())])["adaptive"]["test"])

    def test_test_need_not_come_first(self):
        rows=[((0,0,0,0,0),(3,))]*6+[((0,0,0,0,0),(12,)),((0,0,1,0,0),(20,))]
        trained=teach(rows)
        self.assertEqual(trained["reads"],[21,20])
        model=Plan.load(trained["adaptive"])
        self.assertEqual(model.prefix,(0,1,2))
        self.assertEqual((model.test,model.cut),(2,0))
        self.assertEqual(trained["reads"],exhaustive(rows)[0])

    def test_impossible_tests_and_integer_overflow(self):
        with self.assertRaisesRegex(ValueError,"permutation"):
            Plan((0,0),None,None,(),())
        with self.assertRaisesRegex(ValueError,"purchased"):
            Plan((0,),1,0,(1,),(1,))
        with self.assertRaisesRegex(ValueError,"support"):
            teach([((0,1),(4,))])
        scale=1<<90
        data=[((scale,0,0),(3,)),((scale+3,0,0),(5,))]*12000
        r=teach(data)
        self.assertEqual(r["reads"],[60000,48000])
        self.assertEqual(r["adaptive"]["cut"],scale+1)

    def test_actual_plan_reads_only_bought_values(self):
        program=Plan.load(json.loads(Path("model/read-order.json").read_bytes()))
        for v,budget,out in ((999,1000,True),(1001,1000,False),(Q,Q,None)):
            x=[int(y) for y in readings(lambda t:Q*v//budget)]
            seen=[]
            def read(i):
                self.assertNotIn(i,seen)
                seen.append(i)
                return x[i]
            cut=thresholds(0,budget)
            sign,n,k=program.infer(read,cut)
            self.assertIs(sign,out)
            self.assertEqual(seen,list(program.order(x)[:n]))
            self.assertEqual(n,charge(program,x,proofs(x,cut)))
            self.assertGreater(k,0)
            if out is None:
                self.assertEqual((n,k),(12,108))
