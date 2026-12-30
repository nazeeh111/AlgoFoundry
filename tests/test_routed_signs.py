"""Exercise the comparison programs on the original replay interface."""
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import json

from algofoundry import routed_replay, routed_signs
from bench.routed_train import fit, pool, trial
from verification.routed_signs import cases, check_graph, load_bytes, transitions
from verification.routed_ties import bottom_up, register


class SignedTrees(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.replay = routed_replay.load()
        cls.forest = routed_signs.load()
        cls.data = json.loads(Path("results/routed/signs.json").read_bytes())
        cls.graph = json.loads(Path("model/routed-signs.json").read_bytes())

    def test_all_patterns_and_extreme_scales(self):
        for v,out in zip(self.data["examples"],self.data["classes"],strict=True):
            # Multiplying all three entries preserves signs and ties.
            large = tuple(x*(10**120+11) for x in v)
            if out == 25:
                with self.assertRaisesRegex(ValueError,"ambiguous"):
                    self.forest.column(large)
                with self.assertRaisesRegex(ValueError,"ambiguous"):
                    self.forest.advance(0,v)
            else:
                self.assertEqual(self.forest.column(large),out)
                self.assertEqual(self.replay.column(large),out)
                for state,row in enumerate(self.replay.transitions):
                    self.assertEqual(self.forest.advance(state,v), row[out])

    def test_one_unit_either_side_of_each_plane(self):
        seen = set()
        for point in self.data["examples"]:
            a,b,c = point
            equal = [n for n,(x,y,z) in enumerate(self.data["planes"]) if a*x+b*y+c*z == 0]
            if len(equal) != 1 or equal[0] in seen:
                continue
            plane = equal[0]
            seen.add(plane)
            j = self.data["planes"][plane].index(1) if 1 in self.data["planes"][plane] else \
                self.data["planes"][plane].index(-1)
            for perturb in (-1,0,1):
                task = [u*10**120 for u in point]
                task[j] += perturb
                try:
                    expected = self.replay.column(task)
                except ValueError:
                    with self.assertRaises(ValueError):
                        self.forest.column(task)
                else:
                    self.assertEqual(self.forest.column(task),expected)
        self.assertEqual(seen, set(range(30)))

    def test_independent_updates_to_the_actual_weights(self):
        witness = json.loads(Path("results/routed/replay-witnesses.json").read_bytes())
        orders = [witness["maximum"], [[2,4,1],[2,3,4]], [[2,4,3],[2,3,4]]]
        for course in orders:
            w, state, past = [0]*8, 0, []
            for triple in course:
                past.append(trial(tuple(triple)))
                model,_ = fit(31,pool(past),w)
                w = model["weights"]
                state = self.forest.advance(state,triple)
                self.assertEqual(self.replay.policy(state),model)

    def test_no_online_fitter_or_alphabet_lookup(self):
        with patch("algofoundry.routed_replay.task_codes", side_effect=AssertionError), \
             patch.object(Path,"read_bytes",side_effect=AssertionError):
            state = self.forest.advance(0,(2,4,3))
            self.assertEqual(self.forest.advance(state,(2,3,4)),29)
            self.assertEqual(self.forest.column((2,3,4)),6)

    def test_reject_bad_inputs(self):
        for v in ((2,1,1),(1,1,2),(True,3,3),(3,0,1),(1,1),(1,3,3,1),(1.0,3,3)):
            with self.assertRaises(ValueError):
                self.forest.advance(0,v)
        for state in (-1,0.0,False,117):
            with self.assertRaises(ValueError):
                self.forest.advance(state,(2,3,4))
        with patch.object(Path,"read_bytes",return_value=b"{}"):
            with self.assertRaisesRegex(ValueError,"comparison graph"):
                routed_signs.load()

    def test_reject_incomplete_coverage_and_false_depth(self):
        model, log = load_bytes()
        wrong = deepcopy(self.data)
        wrong["examples"][1] = wrong["examples"][0]
        with self.assertRaisesRegex(ArithmeticError, "duplicated"):
            cases(model,log,wrong)
        words, outcomes = cases(model,log,self.data)
        bad = deepcopy(self.data["strict"])
        bad["weights_state"][0] -= 1
        with self.assertRaisesRegex(ArithmeticError, "path length"):
            check_graph(self.graph,words,outcomes,self.data["planes"],self.replay.transitions,bad)
        graph = deepcopy(self.graph)
        graph["nodes"][0][-1] = 117
        with self.assertRaisesRegex(ArithmeticError, "illegal node"):
            check_graph(graph,words,outcomes,self.data["planes"],self.replay.transitions,self.data["strict"])
        wrong = deepcopy(self.data)
        wrong["strict"]["weights_state"][0] = 0
        with self.assertRaisesRegex(ArithmeticError, "increased"):
            transitions(wrong,model["machines"])

    def test_residuals_with_self_loops_and_same_outputs(self):
        # Reaching an equal-output state can be indistinguishable from a
        # loop, but a future distinguishing step must prevent a merge.
        states = [(set(),0),({1},0),({1,2},1)]
        table, groups = bottom_up(states,[[1,2],[1,2],[2,2]])
        self.assertEqual((table,groups),([[0,1],[1,1]],[0,0,1]))
        _, groups = bottom_up(states,[[1,0],[1,2],[2,2]])
        self.assertEqual(groups,[0,1,2])
        with self.assertRaisesRegex(ArithmeticError,"nontrivial cycle"):
            bottom_up(states,[[1,0],[0,2],[2,2]])

    def test_unreported_rise_and_impossible_partition_cost(self):
        rows = [[0,0,1],[1,0,1]]
        registry = {}
        claims = [[-1,1],[0,4],[1,1]]
        self.assertEqual(register(rows,[6,7],claims,registry),[(0,2,1)])
        with self.assertRaisesRegex(ArithmeticError,"edge counts"):
            register(rows,[6,7],[[0,5],[1,1]],registry)
        with self.assertRaisesRegex(ArithmeticError,"one partition"):
            register([[1,1,0],[0,1,0]],[7,6],claims,registry)
