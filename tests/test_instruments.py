from copy import deepcopy
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json
import runpy
from unittest import TestCase

from algofoundry.coordinate_repair import middle,repair
from algofoundry.instruments import Instrument,TRIAL,stream
from algofoundry.response_solver import real,threshold
from bench.instrument_panel import norm,inputs
from bench.signed_metrics import paired
from tempfile import TemporaryDirectory


class Instruments(TestCase):
    def test_fixture_and_certificates(self):
        audit = runpy.run_path("verification/instruments.py")
        records = norm(list(stream(TRIAL)))
        for k,r in zip(audit["keys"](True),records,strict=True):
            generated = audit["regenerate"](TRIAL,k)
            self.assertEqual(r,dict(key=k,spec=generated))
            spec = Instrument.parse(generated)
            self.assertEqual(audit["system"](generated)[3],list(map(list,spec.columns)))
        for r in (records[0],records[12]):
            opt,basis = real(Instrument.parse(r["spec"]))
            doc = norm(threshold(opt,basis,max_subproblems=50000)["proof"])
            audit["verify"](doc)
            for field in ("row","x","dual"):
                other = deepcopy(doc)
                other[field][0] = int(F(other[field][0]))+12345
                with self.assertRaises(ValueError):
                    audit["verify"](other)

    def test_no_witness_input(self):
        rows = [dict(r,bits=1) for r in norm(list(stream(TRIAL)))]
        with TemporaryDirectory() as dest:
            path = Path(dest)/"disclosure.json"
            data = dict(seed=TRIAL,tasks=rows)
            path.write_text(json.dumps(data))
            self.assertEqual(inputs(TRIAL,path),rows)
            rows[-1]["winner"] = [0,3,2]
            path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                inputs(TRIAL,path)

    def test_weighted_median(self):
        grid = list(range(-4,5))
        for weights in product((1,2,4),repeat=3):
            pts = list(zip((-3,-1,4),weights,strict=True))
            costs = {x:sum(w*abs(x-a) for a,w in pts) for x in grid}
            best = [x for x,v in costs.items() if v==min(costs.values())]
            self.assertEqual(middle(pts),(best[0],best[-1]))
        spec = Instrument.parse(next(stream(TRIAL))["spec"])
        z = [4]*spec.size
        changed,trace = repair(spec,8,z)
        self.assertEqual(len(trace),spec.size)
        spec.test(spec.construct(changed,8),8)
        self.assertEqual(z,[4]*spec.size)

    def test_signs_are_at_instrument_level(self):
        values={"ray-0-5-0-uniform":2,"ray-0-5-0-unequal":-2,
                "ray-0-5-1-shift":1,"ray-1-6-0-unequal":1}
        result=paired(values)
        self.assertEqual(result["p"],"1/4")
        self.assertEqual(result["blocks"],3)
        self.assertFalse(result["passes"])


    def test_coordinate_failure_recovery_and_corruption(self):
        from bench.physical_retry import replacement
        from algofoundry.scan_search import read
        proof = read("examples/light-band-proof.json")
        ref = runpy.run_path("verification/physical_retry.py")
        spec = Instrument.parse(proof["spec"])
        first = [5]*spec.size
        backup = proof["x"][-spec.size:]
        g = 1<<proof["bits"]
        trials = [dict(coords=first),dict(coords=backup)]
        item = replacement(spec,g,first,backup)
        item["success"] = item["price"]<=g*F(proof["real"])*(1+F(spec.tolerance))
        self.assertFalse(item["fallback"])
        self.assertEqual(ref["validate"](proof,item,trials),item["success"])
        # The zero vector is coordinate-stationary on this example,
        # even though moving several coordinates would reduce its cost.
        zero = [0]*spec.size
        stay = replacement(spec,g,zero,backup)
        self.assertTrue(stay["fallback"])
        self.assertEqual(stay["coords"],backup)
        stay["success"] = True
        self.assertTrue(ref["validate"](proof,stay,[dict(coords=zero),dict(coords=backup)]))
        for key in ("trace","success","price","coords"):
            wrong = deepcopy(item)
            if key=="trace":
                wrong["trace"][1][0] = "-99997"
            elif key=="coords":
                wrong[key][0]+=1
            else:
                wrong[key] = not item[key] if key=="success" else item[key]+1
            with self.assertRaises(ValueError):
                ref["validate"](proof,wrong,trials)

    def test_reserved_layout_and_full_domain_sizes(self):
        # This is a generator-only check on unrelated fixture strings.
        # No study seed, optimization or outcome evaluation is involved.
        from algofoundry.instruments import devices_for
        independent = runpy.run_path("verification/instruments.py")
        for name,n in (("ray",8),("moment",32)):
            s=9
            used=set()
            for key in (TRIAL,"collision-check","collision-check-2"):
                labels=set()
                for i in range(1 if key==TRIAL else 8):
                    design=devices_for(key,name,3,s,i,n)
                    expected=independent["layout"](key,name,3,n,s,i)
                    self.assertEqual(expected,list(map(list,design)))
                    tag=tuple(sorted(design))
                    self.assertNotIn(tag,labels)
                    self.assertNotIn(tag,used)
                    labels.add(tag)
                if key==TRIAL:
                    used.update(labels)

    def test_nominal_thresholds_and_ceiling(self):
        from bench.instrument_results import rules
        from bench.instrument_panel import LEGACY
        controls = ("centroid","fixed","after-216","after-432","after-624","dual","incident",
                    "neighbors","permuted","opposite","witness","swap","low-only","high-only",
                    "vertex","half","double","dual-one","frontier","frontier-initial",*LEGACY,
                    *("beam-%02d"%i for i in range(18)))
        report = {k:{"comparisons":{name:{"passes":True} for name in controls}}
                  for k in ("total","moment","ray","moment-shift","ray-shift")}
        self.assertTrue(all(rules(report,None).values()))
        report["ray"]["comparisons"]["after-624"]["passes"]=False
        outcome=rules(report,None)
        self.assertTrue(outcome["transfer"] and outcome["search"])
        self.assertFalse(outcome["local"] or outcome["cumulative"])
        report["moment-shift"]["comparisons"]["beam-09"]["passes"]=False
        self.assertFalse(rules(report,None)["shift"])
        report["moment"]["comparisons"]["fixed"]["passes"]=False
        self.assertFalse(rules(report,None)["transfer"])
        self.assertEqual(paired({"a-unknown":0})["p"],"1")
