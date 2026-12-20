"""Public certificate tampering must never change the mathematical answer."""
import copy
import json
import unittest
from pathlib import Path
from algofoundry.noise_proof import certification
from algofoundry.signal import Spec,geometry
from algofoundry.slices import Run
from verification.noise import certificate


class NoiseProofTest(unittest.TestCase):
    def test_public_certificates(self):
        rows=sorted(Path("results/short-proofs").glob("*.json"))
        self.assertEqual(len(rows),20)
        self.assertEqual(sum(certificate(json.loads(p.read_bytes())) for p in rows),80)

    def test_mutations(self):
        clean=json.loads(Path("results/short-proofs/derivative-08-15.json").read_bytes())
        self.assertEqual(certificate(clean),10)
        for change in range(8):
            data=copy.deepcopy(clean)
            if change==0:
                data["proof"][3].pop()
            elif change==1:
                data["proof"][1][0]=0
            elif change==2:
                data["proof"][2][1]+=100000
            elif change==3:
                data["numerator"][1]*=-1
            elif change==4:
                data["dual"][4]="0"
            elif change==5:
                data["proof"][0]=99
            elif change==6:
                data["bits"]-=1
            else:
                data["proof"][1]=data["proof"][2]
            with self.assertRaises(ValueError):
                certificate(data)

    def test_small_inputs(self):
        for spec in (Spec(1,3),Spec(3,6,(1,)),Spec(3,6,(1,2,2,4),(1,3,2,1,4,1,2))):
            g=geometry(spec)
            x=Run(g,"mrv","middle").solve()["result"]
            cert=certification(g,x)
            self.assertEqual(certificate(cert)>0,x["bits"]>0)
