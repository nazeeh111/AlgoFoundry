from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import json

from algofoundry.routed_transfer import unresolved
from bench import routed_student
from bench.routed_train import trial,pool
from verification.routed import archive,errors,universe
from verification.routed_transfer import check_fit


class Advice(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=archive()["policies"]
        cls.current=pool(routed_student.examples())
        cls.pairs=universe()

    def test_training_reads_only_current_block(self):
        visited=[]
        def observe(key):
            self.assertEqual(max(key),4)
            self.assertTrue(all(1<=v<=4 for v in key))
            visited.append(key)
            return trial(key)
        teacher=json.loads(Path("model/routed-teacher.json").read_bytes())
        with patch.object(routed_student,"trial",observe),patch("builtins.open",side_effect=AssertionError),\
             patch.object(Path,"open",side_effect=AssertionError):
            result=routed_student.train(teacher)
        self.assertEqual(len(visited),37)
        self.assertEqual(len(set(visited)),37)
        self.assertEqual(result["model"],self.data["final"])
        self.assertEqual(result["hint"],(20,1))

    def test_invariant_under_reordering_the_examples(self):
        teacher=self.data["three"]
        self.assertEqual(unresolved(self.current,31,teacher),
                         unresolved(list(reversed(self.current)),31,teacher))
        self.assertEqual(unresolved(self.current,31,teacher).preference,(20,1))
        self.assertFalse(unresolved(self.current,31,self.data["two"]).preference)
        self.assertFalse(unresolved([(1,2)],31,teacher).preference)
        with self.assertRaises(ValueError):
            unresolved([],31,teacher)

    def test_exact_budget(self):
        with self.assertRaises(ValueError):
            routed_student.refit(self.current,31,[(20,1)],budget=1449)
        exact=routed_student.refit(self.current,31,[(20,1)],budget=1450)
        self.assertEqual(exact["model"],self.data["final"])
        self.assertEqual(exact["margin_evaluations"],1450)
        self.assertEqual(len(errors(exact["model"]["weights"],self.pairs)),0)

    def test_underidentified(self):
        for quiet in (-4,-5,-6):
            w=[quiet,3,-3,2,-2,0,0,0]
            self.assertFalse(errors(w,self.current))
            self.assertEqual(len(errors(w,self.pairs)),4 if quiet>-6 else 0)
        bad=routed_student.refit(self.current,31,[(1,20)])
        self.assertEqual(bad["model"],self.data["no_replay"])

    def test_corrupted_fit(self):
        original=routed_student.train(self.data["three"])
        for k in ("budget","update","wrong_hint"):
            result=deepcopy(original)
            if k=="budget":
                result["margin_evaluations"]-=1
            elif k=="update":
                result["updates"][0][2][0]+=1
            pairs=self.current+([(20,1)] if k!="wrong_hint" else [(1,20)])
            with self.assertRaises(ArithmeticError):
                check_fit(result,pairs,[0]*8,self.pairs)
