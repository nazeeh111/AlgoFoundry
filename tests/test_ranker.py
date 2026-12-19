import json
from pathlib import Path
import unittest
from algofoundry.ranker import synthesize_certified
from algofoundry.matrix import Matrix, validate
from algofoundry.compress_test import mixed
from algofoundry.compress import NAMES
from verification.structures import independent
from algofoundry.cactus_compiler import squares


class RankerTest(unittest.TestCase):
    def test_model(self):
        source=json.loads(Path("results/compression/joint.json").read_text())["exact"]["late"]
        saved=json.loads(Path("model/priority.json").read_text())
        self.assertEqual(source["w"],saved["coefficients"])
        self.assertEqual(NAMES[source["obs"]],saved["observation"])

    def test_source(self):
        for row in json.loads(Path("results/compression/source.json").read_text()):
            t=Matrix("scalar",1,1,tuple((0,0,x,0,0) for x in row["taps"]))
            p,proof=synthesize_certified(t,audit=True)
            self.assertEqual(t.direct-len(p["ops"]),row["optimum_saving"])
            validate(t,p)

    def test_mixed(self):
        for name,t in mixed():
            best,_=independent(squares(t)[1])
            p,proof=synthesize_certified(t,audit=True)
            self.assertEqual(t.direct-len(p["ops"]),best)
            validate(t,p)

    def test_191(self):
        for row in json.loads(Path("results/basis/cases.json").read_text()):
            t=Matrix.sets("basis",row["rows"])
            p,proof=synthesize_certified(t,audit=True)
            self.assertEqual(t.direct-len(p["ops"]),row["values"][0])

    def test_cactus_alone_does_not_imply_packing(self):
        # Three translated pairs give a triangle of overlapping witnesses.
        # Each intersection uses two taps, violating linearity.
        t=Matrix("three-pairs",1,1,tuple((0,0,i,0,0) for i in [0,1,10,11,30,31]))
        p=dict(task=t.name,inputs=1,ops=[[0,0,1,0,0],[1,1,10,0,0],[2,1,30,0,0]],out=[[3,0,0,0]])
        validate(t,p)
        self.assertEqual(t.direct-len(p["ops"]),2)
        with self.assertRaisesRegex(ValueError,"share more than one tap"):
            synthesize_certified(t)

    def test_refusal(self):
        t=Matrix("nonlinear",1,1,tuple((0,0,i,0,0) for i in range(6)))
        with self.assertRaises(ValueError):
            synthesize_certified(t)
        t=Matrix.sets("triple",[[0,1]]*3)
        with self.assertRaises(ValueError):
            synthesize_certified(t)
