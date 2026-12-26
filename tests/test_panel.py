"""Check the reader against every compatible outcome table on small panels."""
from itertools import product
from random import Random
from unittest import TestCase

from algofoundry.panel import Panel
from algofoundry.closure import cover,densest,closure
from bench.packed_gap import stress


def truth(paths,known):
    totals=[]
    for policy in paths:
        losses=[next((j for j,p in enumerate(trace) if known[i,p]),len(trace))
                for i,trace in enumerate(policy)]
        totals.append(losses)
    answers=[]
    for omit in [None,*range(len(paths[0]))]:
        costs=[sum(d for i,d in enumerate(profile) if i!=omit) for profile in totals]
        winners=[k for k,v in enumerate(costs) if v==min(costs)]
        answers.append(dict(omit=omit,loss=min(costs),winners=winners,
                       replay=[] if omit is None else [totals[p][omit] for p in winners]))
    return answers


class FiniteTables(TestCase):
    def test_all_completions(self):
        rng=Random(417)
        for _ in range(9):
            paths=[[[rng.choice([3,"trial"]) for j in range(rng.randint(1,3))]
                     for i in range(2)] for p in range(4)]
            reader=Panel(paths)
            for vals in product([None,True,False],repeat=len(reader.code)):
                seen={a:v for a,v in zip(reader.code,vals) if v is not None}
                absent=[a for a in reader.code if a not in seen]
                possible=[truth(paths,{**seen,**dict(zip(absent,v))})
                          for v in product((False,True),repeat=len(absent))]
                value=possible[0] if all(t==possible[0] for t in possible) else None
                self.assertEqual(reader.audit(seen.items()),value)
                if not absent:
                    for single in (True,False):
                        log=reader.compress(seen.items(),single=single)
                        self.assertEqual(reader.audit(log["retained"]),value)

    def test_matching_is_not_guaranteed(self):
        # Coverage sets A,B are optimal together. At the second step a
        # larger, overlapping set attracts the density rule instead.
        sets=[set(range(7)),{0},{1,2,3},{4,5,6},{1,2,4,5}]
        paths=[[[0] for _ in sets]]+[[[int(x in s)] for s in sets] for x in range(7)]
        panel=Panel(paths)
        table=[((i,p),not p) for i,p in panel.code]
        result=panel.compress(table)
        self.assertEqual(result["mandatory"],5)
        self.assertEqual(result["extra"],5)
        shorter=[r for r in table if r[0]!=(4,1)]
        self.assertEqual(panel.audit(shorter),result["audit"])
        for dropped in range(len(shorter)):
            self.assertIsNone(panel.audit(shorter[:dropped]+shorter[dropped+1:]))

    def test_literal_table(self):
        example=stress(8)
        reader=Panel(example["paths"])
        for single,n in ((False,71),(True,97)):
            log=reader.compress(example["observations"],single=single)
            self.assertEqual(len(log["retained"]),n)
            self.assertEqual(log["mandatory"],25)
            self.assertEqual(log["audit"],truth(example["paths"],dict(example["observations"])))

    def test_invalid(self):
        for paths in ([],[[]],[[[]]],[[[1]],[[1],[2]]],[[[None]]]):
            with self.assertRaises(ValueError):
                Panel(paths)
        f=Panel([[[1,"x"]]])
        for log in ([((1,"x"),True)],[((0,1),True)]*2,[((0,1),1)],[((0,True),True)]):
            with self.assertRaises(ValueError):
                f.audit(log)
        with self.assertRaises(ValueError):
            f.compress([])
        # The integer-indexed oracle refuses mixed types, Panel above accepts them.
        with self.assertRaisesRegex(ValueError,"integer tasks"):
            cover([(1,{"a":[frozenset([0])],1:[frozenset([1])]})])
        for fn in (lambda x:closure(x,1),densest):
            with self.assertRaisesRegex(ValueError,"integer labels"):
                fn({frozenset(["x",1]):1})
