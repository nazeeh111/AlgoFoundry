from unittest import TestCase
from unittest.mock import patch
from pathlib import Path
from itertools import product
from copy import copy
import runpy
from bench import read_cost as timing


class CommonOrigin(TestCase):
    def test_paired_runs_and_mutations(self):
        audit=runpy.run_path("verification/read_cost.py")
        models=timing.policies()
        selected=("heat-0-4-0-uniform","aperture-0-4-0-shift","wave-0-6-0-uniform",
                  "fringe-0-6-0-unequal")
        root=Path("results/read-cost")
        for key in selected:
            with self.subTest(key=key):
                task,doc,_=audit["load"](key)
                kind=timing.SignedField if key.startswith(("wave","fringe")) else timing.Field
                spec=kind.parse(doc["spec"])
                record=timing.one((key,spec,doc["bits"]),models)
                stored=timing.read(root/(key+".json"))
                for field in ("bills","digest","success","n","key"):
                    self.assertEqual(record[field],stored[field])
                times=audit["verify"](root,[key])
                self.assertEqual(times["total"]["work"],stored["bills"])
                for actor in timing.ARMS:
                    self.assertEqual(len({timing.order(key,k).index(actor) for k in range(3)}),3)
                saved=audit["verify"].__globals__["read"]
                def corrupt(path):
                    d=saved(path)
                    if Path(path).parent==root:
                        d["bills"]["refit"]["reads"]+=1
                    return d
                with patch.dict(audit["verify"].__globals__,{"read":corrupt}):
                    with self.assertRaises((ValueError,RuntimeError,AssertionError)):
                        audit["verify"](root,[key])

    def test_no_machine_integer_wrap(self):
        _,s,bits=next(timing.stream())
        item=timing.Task(timing.real(s)[0],bits)
        paths=list(product((0,1),repeat=item.h))
        for p in paths[::2]:
            item.split(p[:-1])
        x=copy(item)
        x.gain=1<<64
        with self.assertRaises(ValueError):
            timing.batch_prices(x,paths)
