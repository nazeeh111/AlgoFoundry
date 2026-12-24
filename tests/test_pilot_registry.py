"""An older diagnostic must not grow when the subsequent registry grows."""
import json
from pathlib import Path
import unittest
from bench.round_diagnostic import PILOT_DIRECT, PILOT_FIXED
from algofoundry.round_controls import DIRECT
from algofoundry.rounding import FIXED


class PilotActors(unittest.TestCase):
    def test_pilot_and_later_controls(self):
        early=set(PILOT_DIRECT)|set(PILOT_FIXED)|{"short-0","short-1","short-2"}
        later={"no-dual","plain-weight","no-shift"}
        self.assertEqual(len(early),18)
        self.assertLessEqual(set(PILOT_FIXED),set(FIXED))
        self.assertLessEqual(set(PILOT_DIRECT)|later,set(DIRECT))
        self.assertFalse(early & later)
        saved=json.loads(Path("results/round-pilots/diagnostic.json").read_bytes())
        sizes={"derivative":192,"forecast":30,"block":30}
        self.assertEqual(set(saved["examples"]),set(sizes))
        for group,count in sizes.items():
            panel=saved["examples"][group]
            self.assertEqual(len(panel["cases"]),count)
            self.assertLessEqual(early,set(panel["totals"]))
            self.assertFalse(later & panel["totals"].keys())
            for key,case in panel["cases"].items():
                self.assertEqual(early,set(case["actions"]),key)
        for path in Path("results/round-panel").glob("*-*.json"):
            self.assertLessEqual(later,json.loads(path.read_bytes())["methods"].keys(),path.name)
