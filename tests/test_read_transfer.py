"""Small, independent timing and probability checks for frozen store access."""
from fractions import Fraction as F
from itertools import product
from random import Random
from unittest import TestCase

from algofoundry.fields import suite
from algofoundry.precision_search import prepare_problem
from algofoundry.two_attempts import Task
from bench.read_transfer import exact_tail,policy_store,run_case,summarize
from bench.field_metrics import tail


class ReadingPanel(TestCase):
    def test_packed_coefficients_match_signs(self):
        rng=Random(88902)
        for n in range(13):
            d=[rng.choice([-4,0,3,0,1]) for i in range(n)]
            up=sum(sum(t*v for t,v in zip(sign,d))>=sum(d) for sign in product((-1,1),repeat=n))
            self.assertEqual(exact_tail(iter(d)),F(up,1<<n))
            self.assertEqual(exact_tail([-9*k for k in d]),F(tail([-9*k for k in d])))
        for k in (96,-96,0):
            self.assertEqual(exact_tail([k]*72),F(1,1<<72) if k>0 else F(1))

    def test_common_reading_menu_and_blocking(self):
        plans=policy_store()
        rows=[]
        for item in suite("fixtures",True):
            if "-0-2-0-" not in item["key"]:
                continue
            opt,_=prepare_problem(item["spec"])
            task=Task(opt,0)
            result,times=run_case(item["key"],task,plans)
            rows.append(result)
            self.assertEqual(len(result["direct"]),task.submissions)
            self.assertEqual(len(result["stored"]),2)
            scores=result["actors"]
            self.assertEqual(len(times["programs"]),len(plans)+1)
            for name,r in scores.items():
                if name.endswith("-static") or name=="listed":
                    self.assertGreaterEqual(r["total"],scores["oracle"]["total"])
                self.assertGreaterEqual(r["total"],scores["lower"]["total"])
        summary=summarize(rows)
        self.assertEqual(summary["groups"]["all"]["comparisons"]["oracle"]["blocks"],2)
        self.assertEqual(summary["groups"]["heat-shift"]["paths"],2)
