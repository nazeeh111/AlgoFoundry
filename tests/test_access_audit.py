"""Independent reconstruction detects bad bands, altered replies and summaries."""
from copy import deepcopy
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
from random import Random
from unittest import TestCase

from bench.read_transfer import exact_tail,run_case,policy_store
from algofoundry.fields import suite
from algofoundry.precision_search import prepare_problem
from algofoundry.response_solver import threshold
from algofoundry.two_attempts import Task
from verification.read_transfer import order,read,control,verify_case,tail


class AccessAudit(TestCase):
    def test_exact_sign_tails(self):
        rand=Random(9589)
        for n in range(9):
            for _ in range(8):
                row=[rand.randint(-11,5)*4 for i in range(n)]
                p=sum(sum(u*s for u,s in zip(row,sign))>=sum(row) for sign in product((-1,1),repeat=n))
                self.assertEqual(tail(row),F(p,1<<n))
                self.assertEqual(exact_tail(row),F(p,1<<n))
        for m in (24,72,144):
            x=[rand.randint(-12,18)*rand.choice((1,16)) for _ in range(m)]
            self.assertEqual(exact_tail(x),tail(x))

    def test_exact_physics_and_mutations(self):
        w=order["actors"]({name:read(Path("results/read-order")/(name+".json"))
                           for name in order["NAMES"]})
        for row in list(suite("fixtures",True))[5::12]:
            opt,root=prepare_problem(row["spec"])
            report=threshold(opt,root,max_subproblems=20000)
            proof=report["proof"]
            task=Task(opt,proof["bits"])
            record,_=run_case(row["key"],task,policy_store())
            record=json.loads(json.dumps(record))
            case=control["geometry"](dict(proof,spec=row["spec"]))
            error,valid=verify_case(case,w,record)
            self.assertLessEqual(error,10)
            fake=deepcopy(record)
            fake["stored"][0][9]+=30
            with self.assertRaisesRegex(ValueError,"calibration failure"):
                verify_case(case,w,fake)
            fake=deepcopy(record)
            fake["verdict"]="#"+fake["verdict"][1:]
            with self.assertRaisesRegex(ValueError,"reply mismatch"):
                verify_case(case,w,fake)
            fake=deepcopy(record)
            fake["actors"]["stage-1"]["checks"]+=1
            with self.assertRaisesRegex(ValueError,"different read cost"):
                verify_case(case,w,fake)
