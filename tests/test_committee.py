"""Check support and lookahead identities against explicit complete programs."""
from itertools import product
from hashlib import sha256
from random import Random
from unittest import TestCase
from algofoundry.committee import counters,run,SmallFit
from algofoundry.center_fit import pair
from algofoundry.trial_priority import contest


class Committee(TestCase):
    def setUp(self):
        self.rows=[dict(unit=2,ranges=[[[0,0,1],[2,1,2],[4,2,1]],[[i,2,0],[4,0,2]]],
                        features=dict(mean=-i,largest=i,smallest=i%2,spread=int(i>0))) for i in range(3)]

    def test_every_partial_failure_set(self):
        solver=SmallFit(self.rows)
        keys=list(solver.index)
        seen=set()
        choices=[]
        for a in solver.actions:
            choices.append([pair(r,a) for r in self.rows])
        for cut in solver.subset:
            for a,b in product(solver.actions,repeat=2):
                choices.append([pair(r,a if cut[i] else b) for i,r in enumerate(self.rows)])
        for mask in range(1<<len(keys)):
            fail={u for j,u in enumerate(keys) if mask>>j&1}
            loss,policy,features,w,z=counters(solver,self.rows,fail)
            eligible=[]
            for program in choices:
                price=0;positions={}
                for i,(a,b) in enumerate(program):
                    if (i,a) in fail:
                        price+=1
                        if (i,b) in fail:price+=1
                        else:positions[i,b]="retry"
                    else:positions[i,a]="double" if (i,b) in fail else "first"
                eligible.append((price,positions))
            self.assertEqual(loss,min(x[0] for x in eligible))
            best=[info for n,info in eligible if n==loss]
            near=[info for n,info in eligible if n==loss+1]
            self.assertEqual((w,z),(len(best),len(near)))
            for key,out in features.items():
                da=solver.solve(fail|{key})[0]-loss
                seen.add(da)
                self.assertEqual(da*10000,out[2]+out[9])
                u=sum(key in x for x in best)
                v=sum(key in x for x in near)
                self.assertEqual(out[:2],(u*10000//w,(u+v)*10000//(w+z)))
                self.assertEqual(out[3],sum(x.get(key)=="retry" for x in best)*10000//u)
                self.assertEqual(out[4],sum(x.get(key)=="double" for x in best)*10000//u)
        self.assertEqual(seen,{0,1,2})

    def test_cold_fits(self):
        rng=Random(341287)
        for size in range(1,4):
            rows=self.rows[:size]
            solver=SmallFit(rows)
            for i in range(18):
                facts={v for v in solver.index if rng.randrange(2)}
                w=[rng.randrange(-5,5) for j in range(16)]
                terms=[[0,j,t] for j,t in enumerate(w) if t]
                buy=lambda i,j:(i,j) in facts
                old=contest(rows,buy,w,seed=str(i))
                got=run(rows,terms,buy,str(i))
                self.assertEqual([e["query"] for e in got["history"]],
                                 [q[:2] for e in old["history"] for q in e["queries"]])
                for law in [terms,[[0,16,8],[0,7,-2],[7,9,-1]],[[0,18,1],[0,25,1]]]:
                    q=run(rows,law,buy,str(i))
                    expected,g=solver.solve(facts)
                    self.assertEqual((q["loss"],q["weights"]),(expected,g.export()))
                    self.assertEqual(len({tuple(z["query"]) for z in q["history"]}),q["queries"])
