import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from algofoundry.predict import propose,remaining_law
from verification.prediction import verify


class RemainingInference(TestCase):
    def test_selected_cycle(self):
        row=json.loads(Path('examples/prediction/remaining-cycle.json').read_bytes())
        def signal(i):
            return 2*i**3-3*i+20+(i%2)*(9-2*i)
        self.assertEqual(row["readings"],list(map(signal,range(21))))
        record,certificate=propose(row,remaining=True)
        self.assertEqual(record["value"],str(signal(-1)))
        self.assertEqual(record["policy"],"remaining")
        self.assertNotIn("updates",record)
        self.assertEqual(record["attempts"][0]["choices"],[1,1,0,1,0])
        self.assertEqual(verify(certificate),9)
        original,proof=propose(row)
        self.assertIsNone(proof)
        self.assertIsNone(original["first_success"])
        with self.assertRaises(ValueError):
            propose(row,budget=8,remaining=True)
        with self.assertRaises(ValueError):
            propose(row,updates=0,remaining=True)

    def test_reject_weight_edit(self):
        with TemporaryDirectory() as path:
            root=Path(path)
            (root/"model").mkdir()
            (root/"model/remaining.json").write_bytes(Path("model/remaining.json").read_bytes().replace(
                b'"cut":3',b'"cut":4'))
            with self.assertRaises(ValueError):
                remaining_law(root)
