import json
from pathlib import Path
import subprocess
import sys
import unittest
import importlib.util
from tempfile import NamedTemporaryFile


class CliTest(unittest.TestCase):
    @staticmethod
    def discovery(*argv):
        result=subprocess.run([sys.executable,"-B","-m","algofoundry",*argv],
                              text=True,capture_output=True,check=True)
        return json.loads(result.stdout)

    def test_integer_models(self):
        for option in (["--certified"],["--priority","results/pair/priority.json"]):
            result=self.discovery(*option,"--matrix","examples/obstruction.json")
            self.assertEqual((result["direct"],result["minimum"],result["additions"]),(30,23,23))

    @unittest.skipUnless(importlib.util.find_spec("safetensors"),"optional weights package")
    def test_export(self):
        weights=["--weights","model/model.safetensors"]
        for args in (["--taps","0","1","3","5","6","8","10","11","13"],["--mask","examples/patch.txt"]):
            expected=self.discovery(*args)
            actual=self.discovery(*weights,*args)
            self.assertEqual(actual["program"]["ops"],expected["program"]["ops"])
            self.assertEqual(actual["program"]["out"],expected["program"]["out"])
            self.assertEqual(actual["native_sha256"],
              "5576172b17d01bf88946c0534937ab521f53a96f4d51e140877416cc51de2958")

    def test_preserve_output(self):
        with NamedTemporaryFile(dir="build",suffix=".json") as scratch:
            f=Path(scratch.name)
            scratch.write(b"keep")
            scratch.flush()
            with self.assertRaises(subprocess.CalledProcessError):
                self.discovery("--mask","examples/patch.txt","--out",str(f))
            self.assertEqual(f.read_text(),"keep")
