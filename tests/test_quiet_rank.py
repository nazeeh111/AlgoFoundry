"""Development fixtures use only signed training cases and tiny hand examples."""
from itertools import product
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from algofoundry import quiet_rank as r
from bench.quiet_fit import source


class RankTests(TestCase):
    def test_weights_and_members(self):
        self.assertEqual(r.COUNT,14896)
        self.assertEqual(len(set(r.PROGRAMS)),r.COUNT)
        self.assertEqual(r.PROGRAMS[r.load().choose(r.ALL)],(2,-2,1,-2,1,0))
        self.assertEqual(r.PROGRAMS[r.load("3").choose(r.ALL)],(2,-1,1,0,0,0))
        data = Path("model/quiet-rank.zlib").read_bytes()
        with patch.object(Path,"read_bytes",return_value=data+b"x"):
            with self.assertRaisesRegex(ValueError,"program weights"):
                r.load()

    def test_oracle_contract_and_infeasibility(self):
        rank = r.load()
        self.assertEqual(rank.synthesize(lambda x:1,0),(None,[]))
        with self.assertRaisesRegex(ValueError,"counterexample"):
            rank.synthesize(lambda v:(1,0,0,0,0,0))
        self.assertEqual(len(rank.synthesize(lambda v:[0]*6)[1]),1)
        with self.assertRaisesRegex(ValueError,"counterexample"):
            rank.synthesize(lambda v:(-2,0,0,0,0,0))

    def test_signed_training_response(self):
        rank = r.load()
        examples = list(source())[-1][1]
        possible = [d for _,d in examples if r.valid(d)]
        steps = []
        for ds in possible:
            def verify(program):
                return next((d for d in ds if r.dot(program,d)<=0),None)
            result,calls = rank.synthesize(verify,limit=32)
            self.assertIsNotNone(result)
            self.assertEqual(len(set(v for v,_ in calls)),len(calls))
            self.assertEqual(result.budget,2)
            self.assertIsNone(verify(calls[-1][0]))
            steps.append(len(calls))
        self.assertEqual(len(steps),220)
        self.assertGreater(max(steps),1)

    def test_minimax_by_direct_enumeration(self):
        priors = r.Ranking([0]*r.COUNT)
        for indices in ((1,2,3),(100,108,234,1178),(0,9,212,5467,12091,13991)):
            mask = sum(1<<j for j in indices)
            def cost(i):
                return max(sum(r.dot(r.PROGRAMS[j],d)>0 for j in indices)
                           for d in product((-1,0,1),repeat=6) if r.dot(r.PROGRAMS[i],d)<=0)
            self.assertEqual(r.minimax(mask,priors),min(indices,key=lambda j:(cost(j),j)))
