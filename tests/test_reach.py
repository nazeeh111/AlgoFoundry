"""Tiny exact checks of the correction accounting and the sign monotonicity argument."""
from collections import Counter
from itertools import combinations,product
from unittest import TestCase

from bench.instrument_reach import advance,code,pair
from bench.instrument_sensitivity import probability


class Repairs(TestCase):
    def test_marginals(self):
        groups = [(("a","b"),(-4,-2,0,2)),(("c",),(-2,0,1,4)),
                  (("d","e"),(-4,-2,0,2)),(("f",),(-2,2,0,1))]
        ids = [name for block,_ in groups for name in block]
        def literal(names):
            return tuple(sum(code(debts[j]+2*len(set(block)&set(names))) for block,debts in groups)
                         for j in range(4))
        layers = advance(literal([]),groups,len(ids))
        for size,states in enumerate(layers):
            expected = Counter(literal(names) for names in combinations(ids,size))
            self.assertEqual(expected,Counter({s:w[0] for s,w in states.items()}))
            for state,(n,names) in states.items():
                self.assertEqual(literal(names),state)
                self.assertEqual(len(names),size)

    def test_closed_tails(self):
        for ds in product(range(-2,3),repeat=4):
            baseline = pair(sum(map(code,ds)))[1]
            numer = sum(sum(x*y for x,y in zip(mask,ds))<=0
                        for mask in product((0,1),repeat=len(ds)))
            self.assertEqual(baseline*16,numer)
            self.assertEqual(probability(tuple(abs(x) for x in ds if x),sum(ds)),baseline)
            for i in range(len(ds)):
                word=sum(map(code,ds))-code(ds[i])+code(ds[i]+1)
                self.assertLessEqual(pair(word)[1],baseline)

    def test_early_exit(self):
        """Use real misses, including a later success. Reject a one-miss withdrawal."""
        from pathlib import Path
        from zipfile import ZipFile
        import json
        import runpy
        from bench.signed_metrics import counts
        v=runpy.run_path("verification/instrument_panel.py")
        seed=Path("results/instruments/seed.txt").read_text().strip()
        seen=set()
        with ZipFile("results/instruments/cases.zip") as z:
            for case in json.loads(z.read("source/inputs.json"))["tasks"]:
                key=case["key"]
                agent=json.loads(z.read("panel/local/"+key+".json"))["runs"]["learned"]
                trial=agent["trials"]
                if trial[0]["success"] or trial[-1]["success"] in seen:
                    continue
                seen.add(trial[-1]["success"])
                doc=json.loads(z.read("source/reference/"+key+".json"))["proof"]
                early=dict(agent,distinct=1,trials=trial[:1])
                def accept(row):
                    record=dict(key=key,runs={"learned":row})
                    v["compare"](record,doc,v["registry"](),lambda x:([],None),{},{},{},{},seed)
                self.assertEqual(counts(agent)["loss"],2-int(trial[-1]["success"]))
                accept(agent)
                with self.assertRaisesRegex(ValueError,"stopping rule"):
                    counts(early)
                with self.assertRaisesRegex(ValueError,"guide mismatch"):
                    accept(early)
                if len(seen)==2:
                    break
        self.assertEqual(seen,{True,False})
