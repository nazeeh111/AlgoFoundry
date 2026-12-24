"""Intervene on the fitted schedule and the independently replayed baseline."""
from copy import deepcopy
from fractions import Fraction as F
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from algofoundry.remaining import read, run, trial, prepare, Prediction
from verification.remaining import raw_case, assess, edges
from verification.remaining_panel import baseline_parameters,baseline_path,older


class RuleTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = Path("examples/remaining.json")
        cls.inputs = read(cls.cfg)
        cls.policy = read("model/remaining.json")
        cls.panel = Path("results/marginal-panel")
        cls.cases = [raw_case(cls.panel,i,r) for i,r in enumerate(cls.inputs)]

    def test_retrain(self):
        with TemporaryDirectory() as name:
            d = Path(name)
            run(self.cfg,d)
            self.assertEqual((d/"rules.json").read_bytes(), Path("model/remaining.json").read_bytes())
            self.assertEqual((d/"stages.json").read_bytes(), Path("results/remaining/stages.json").read_bytes())

    def test_forced_cut_and_rejections(self):
        for q in range(0,8):
            candidate = dict(self.policy,cut=q)
            hits = [m["path"]==play(candidate)[0] for m,_,_,play in self.cases]
            self.assertEqual(all(hits),q==3)
        for mode in ("elapsed","constant"):
            for q in range(0,8):
                candidate = dict(self.policy,mode=mode,cut=q)
                self.assertFalse(all(m["path"]==play(candidate)[0] for m,_,_,play in self.cases[:2]))
        proof = read("results/remaining-limit.json")
        self.assertEqual(assess(self.cases,self.policy),proof["margins"])
        self.assertEqual(assess(self.cases,proof["short"]),proof["short_margins"])
        for row in proof["exclusions"]:
            self.assertLess(F(row["normalized_maximum"]),F(-75,100000))
        bad = deepcopy(self.policy)
        bad["laws"] = bad["laws"][::-1]
        with self.assertRaises(ValueError):
            assess(self.cases,bad)

    def test_direction_control_and_baseline(self):
        params=baseline_parameters(Path("results"),Path("model"))
        for x,(meta,obs,_,play) in zip(self.inputs,self.cases):
            spec=Prediction.parse(x["spec"])
            answer,_=trial(prepare(spec,x["bits"]),self.policy)
            self.assertEqual((answer["cost"],answer["success"]),(meta["loss"],True))
            raw=read(self.panel/(x["source"]+".json"))
            ref=raw["reference"]["proof"]
            observations,leaves = older["expand"](ref,older["start"](ref))
            actual=baseline_path(params,observations,leaves)
            self.assertEqual(list(actual),raw["actors"]["learn-288-101"]["choices"])
            # A successful terminal leaf exists. Supplying it as the previous
            # actor's prediction would still disagree with the weights.
            self.assertFalse(leaves[actual][-1])
            self.assertTrue(leaves[tuple(map(int,meta["path"]))][-1])
