"""Unscored, hand-built fixtures only."""
from fractions import Fraction as F
from unittest import TestCase

from bench.line_trial import observe,price,digits,pressure,doubled,examples
from bench.line_metrics import leaderboard,compare
from verification.line_trial import data,vote,pair
from algofoundry.screen import Gate,canonical
from algofoundry.convex import SENSORS


class ForeignLines(TestCase):
    def test_costs(self):
        bank=Gate(canonical())
        for line,(_,function) in zip(examples(),data(True),strict=True):
            for t,candidate in [(1,line),(2,doubled(line))]:
                obs=observe(candidate)
                self.assertEqual(obs.limit+1,function(0)//100)
                self.assertEqual(price(candidate),function(t*100)//100)
                expected=[function(a*t)+function(b*t) for a,b in SENSORS]
                self.assertEqual([v*2 for v in obs.values],expected)
                self.assertEqual(vote(bank.rows,expected+[2*function(0)]),list(bank.evaluate(obs)))
        self.assertEqual(price(digits([5]*64)),0)
        self.assertEqual(price(pressure([(10,12)])),0)

    def test_fixed_counts(self):
        a=leaderboard([[1,2,4],[8,16,32]],6,2)
        self.assertEqual(a["candidates"],9)
        self.assertEqual(a["best"],2)
        self.assertEqual(a["mean"],"2")
        first={0,2}
        second={0,3,4,5,7,8}
        rows=[{"a":[None if x in first else False],"b":[None if x in second else True]}
              for x in range(12)]
        value=compare(rows,"a","b")
        self.assertEqual(F(value["p"]),F(7,64))
        self.assertEqual(value,dict(ties=6,**pair(first,second)))
