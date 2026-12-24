"""Exact comparison of the reported staircase with all adjacent-price tests."""
import json
from pathlib import Path
from unittest import TestCase
from verification.staircase import percent,representative,UPPER,LOWER,SCALE,WIDTH


class Tolerance(TestCase):
    def test_order(self):
        record=json.loads(Path("results/staircase-verified.json").read_bytes())
        self.assertEqual(record["width"],WIDTH)
        self.assertEqual(record["scale"],SCALE)
        levels=record["levels"]
        self.assertEqual([r["depth"] for r in levels],list(range(101,121)))
        self.assertGreater(levels[0]["bounds"][0],UPPER)
        self.assertGreater(levels[-1]["bounds"][0],LOWER)
        self.assertLess(record["upper_witness"][1],LOWER)
        for a,b in zip(levels,levels[1:]):
            if b["bounds"]==a["bounds"]:
                self.assertEqual([2*i for i in a["pair"]],b["pair"])
            else:
                self.assertGreater(a["bounds"][0],b["bounds"][1])
        for r in levels:
            self.assertLess(r["bounds"][1],min(r["left"][0],r["right"][0]))
        cuts=record["stops"]
        self.assertEqual([t["depth"] for t in cuts],[102,105,106,108,109,110,111,116,118,119,121])
        for stop in cuts:
            self.assertEqual(stop["allowance"],percent(stop["units"]))
            lesser=levels[stop["depth"]-102]
            self.assertLess(stop["units"],lesser["bounds"][0])
            if stop["depth"]<121:
                now=levels[stop["depth"]-101]
                self.assertEqual(stop["units"],representative(now["bounds"][1],min(UPPER,lesser["bounds"][0]-1)))

    def test_small_intervals(self):
        self.assertEqual(percent(UPPER),"1")
        self.assertEqual(percent(LOWER),"0.9996")
        self.assertEqual(representative(7154,7391),7200)
        with self.assertRaises(ValueError):
            representative(4,3)
