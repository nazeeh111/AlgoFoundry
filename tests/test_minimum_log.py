"""Check the support argument and adversarial corruptions on exact small cases."""
from itertools import combinations, product
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from unittest import TestCase
import json

from verification.minimum_log import load,lower_bound,max_surplus,raw


class MinimumEvidence(TestCase):
    def test_surplus_exhaustively(self):
        rng=Random(285670)
        for _ in range(120):
            n=rng.randint(2,7)
            vertices=list(range(n))
            mandatory={v for v in vertices if rng.random()<.35}
            terms=[(tuple(rng.sample(vertices,rng.randint(1,2))),rng.randint(1,20))
                   for _ in range(rng.randint(1,18))]
            price=rng.randint(1,20)
            bound,count=max_surplus(terms,mandatory,price)
            best=0
            for length in range(n+1):
                for choice in combinations(vertices,length):
                    if mandatory.issubset(choice):
                        score=sum(w for t,w in terms if all(x in choice for x in t))
                        best=max(best,score-(length-len(mandatory))*price)
            self.assertEqual(best,bound)
            self.assertEqual(count,len({x for t,_ in terms for x in t}-mandatory))

    def test_free_bits_never_exceed_weighted_bound(self):
        # At two rivals the same label can be the first path or a retry.
        # Include arbitrary successes and all possible reported sublogs.
        for truth in product((0,1),repeat=3):
            for seen in product((0,1),repeat=3):
                success={i for i in range(3) if seen[i] and not truth[i]}
                mandatory={0}
                terms=[]
                rivals=[(0,1,3),(2,1,7),(1,2,5)]
                for a,b,w in rivals:
                    if a not in success:
                        terms.append(((a,),w))
                        if b not in success:
                            terms.append(((a,b),w))
                bound,_=max_surplus(terms,mandatory,6)
                for x,y in product((0,1),repeat=2):
                    chosen=[1,x,y]
                    active=[u*v for u,v in zip(truth,chosen)]
                    loss=sum(w*active[a]*(1+active[b]) for a,b,w in rivals)
                    self.assertLessEqual(loss,bound+6*(x+y))

    def test_tampering(self):
        path=Path("results/minimum-log/retained.json")
        data=json.loads(path.read_bytes())
        with TemporaryDirectory() as d:
            target=Path(d)/"tampered.json"
            label=data[0]["observed"][0]
            label[1]=not label[1]
            target.write_bytes(raw(data))
            with self.assertRaisesRegex(ValueError,"wrong label"):
                load(target)
            data[0]["geometry"]["bits"]+=1
            target.write_bytes(raw(data))
            with self.assertRaisesRegex(ValueError,"wrong inputs"):
                load(target)
        for bad in (-1,0,True,1.0):
            with self.assertRaisesRegex(ValueError,"price"):
                lower_bound(dict(capacity=bad,multipliers=[[0,0,"id",1]]),{},None,None,None)
        with self.assertRaisesRegex(ValueError,"optimizer"):
            lower_bound(dict(capacity=40,multipliers=[[702,11542,"id",1]]),{"id":None},
                        None,None,lambda x,y:True)

    def test_inactive_choice(self):
        from verification.minimum_log import FIVE
        from fractions import Fraction
        from collections import Counter
        data=json.loads(Path("results/minimum-log/retained.json").read_bytes())
        multiple=Counter(r["geometry"]["spec"]["family"] for r in data
                         if sum(not Fraction(x) for x in r["geometry"]["row"])>
                            len(r["geometry"]["inactive"]))
        self.assertEqual(multiple,{"cycle":12,"surface":10})
        row=next(r for r in data if r["task"]=="cycle-04-04-shift")
        self.assertEqual(row["geometry"]["inactive"],[2,6,8,9])
        for basis,score,first in [([2,6,8,9],-996631,(1,1,1)),([1,2,4,5],-998539,(0,0,0))]:
            row["geometry"]["inactive"]=basis
            t=FIVE["Restricted"](row)
            self.assertEqual((t.expand(())[0][9],t.candidates(32720,0)[0]),(score,first))
            self.assertEqual(t.seen,{})
