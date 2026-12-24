"""Read back the shipped policy on two unmodified held-out signals."""
import json
from contextlib import redirect_stdout,redirect_stderr
from copy import deepcopy
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from algofoundry.predict import actor,main,propose
from verification.prediction import verify


def read(file):
    return json.loads(Path(file).read_bytes())


class ReleaseInference(TestCase):
    def test_weights_and_search(self):
        for family,key,expect in (("surface","surface-04-07-standard","111"),("cycle","cycle-04-08-standard","104")):
            item=read("examples/prediction/"+family+".json")
            reference=read("results/marginal-panel/"+key+".json")
            self.assertEqual(item["spec"],reference["spec"])
            depth=reference["reference"]["proof"]["bits"]
            for stage in (0,96,192,288):
                rep,proof=propose(item,updates=stage,bits=depth)
                saved=reference["actors"][f"learn-{stage}-101"]
                self.assertEqual(rep["attempts"],[saved])
                self.assertIsNone(proof)
                self.assertEqual("value" in rep,saved["success"])
                if saved["success"]:
                    self.assertEqual(rep["value"],expect)
            rep,proof=propose(item,budget=8)
            self.assertEqual(rep["first_success"],5 if family=="cycle" else 1)
            self.assertEqual(json.loads(json.dumps(rep["attempts"])),reference["agents"]["final"]["history"])
            self.assertEqual(proof["x"],rep["numerator"])
            self.assertEqual(verify(proof),reference["proof_nodes"])
            self.assertEqual(rep["value"],expect)
            damaged=deepcopy(proof)
            damaged["x"][0]+=1
            with self.assertRaises(ValueError):
                verify(damaged)

    def test_no_substitution(self):
        row=read("examples/prediction/cycle.json")
        result,proof=propose(row)
        self.assertIsNone(proof)
        self.assertIsNone(result["first_success"])
        self.assertNotIn("numerator",result)
        self.assertEqual(result["attempts"][0]["cost"],376)
        for invalid in (-1,81,0.5):
            with self.assertRaises(ValueError):
                propose(row,bits=invalid)
        with self.assertRaises(ValueError):
            propose(dict(row,readings=[3]))

    def test_no_overwrite_or_secret_output(self):
        with TemporaryDirectory() as temp,redirect_stdout(StringIO()),redirect_stderr(StringIO()):
            root=Path(temp)
            data=root/"model"
            data.mkdir()
            (data/"marginal.safetensors").write_bytes(b"other")
            (data/"marginal.json").write_bytes(Path("model/marginal.json").read_bytes())
            with self.assertRaises(ValueError):
                actor(root=root)
            out=root/"result.json"
            report=root/"report.json"
            args=["examples/prediction/cycle.json","--proof",str(out),"--report",str(report)]
            with self.assertRaises(SystemExit) as failure:
                main(args)
            self.assertEqual(failure.exception.code,3)
            self.assertFalse(out.exists())
            self.assertIsNone(read(report)["first_success"])
            before=report.read_bytes()
            with self.assertRaises(SystemExit) as refused:
                main([*args,"--budget","8"])
            self.assertEqual(refused.exception.code,2)
            self.assertFalse(out.exists())
            self.assertEqual(before,report.read_bytes())
