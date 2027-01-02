"""Test the deployed JSON bindings and release inventories with real files."""
import json
from hashlib import sha256
from pathlib import Path
from unittest import TestCase

from tools import bundle,discovery_weights
from tools.check_release import DIRECT,members


class NumericalRelease(TestCase):
    def test_deployment_mapping_and_mutations(self):
        def get(path):
            return Path(path).read_bytes()
        actual=discovery_weights.verify(get)
        self.assertEqual(actual,json.loads(get("model/config.json"))["discovery_models"])
        self.assertEqual(set(bundle.DISCOVERY_RULES),set(actual))
        for name,entry in actual.items():
            blob=get(DIRECT[name+".json"])
            self.assertEqual(sha256(blob).hexdigest(),entry["sha256"])
            with self.assertRaisesRegex(ValueError,"frozen export mismatch"):
                discovery_weights.verify(lambda p:b"{}" if p==entry["weights"] else get(p))

    def test_committee_deployment_on_actual_filter_searches(self):
        from algofoundry.committee import run
        from bench.committee_data import lessons
        weights=json.loads(Path("model/committee.json").read_bytes())
        log=json.loads(Path("results/committee/growing.json").read_bytes())["stages"][-1]
        part,_,_,rows,answers,salt=next(lessons())
        self.assertEqual(part,"numerical")
        purchases=[]
        def measure(i,j):
            self.assertNotIn([i,j],purchases)
            purchases.append([i,j])
            return bool(answers[i][j])
        outcome=run(rows,weights,measure,salt)
        self.assertEqual(outcome["queries"],log["trials"][log["trial"]][3][0])
        self.assertEqual(purchases,[a["query"] for a in outcome["history"]])
        self.assertEqual(outcome["fits"],outcome["rejections"]+1)

    def test_committee_source_binding(self):
        def get(name):
            return Path(name).read_bytes()
        p="results/committee/growing.json"
        with self.assertRaisesRegex(ValueError,"unverified committee history"):
            discovery_weights.verify(lambda k:get(k)+b" " if k==p else get(k))
        p="model/committee.json"
        with self.assertRaisesRegex(ValueError,"noncanonical committee"):
            discovery_weights.verify(lambda k:get(k).replace(b"[0,",b"[false,",1) if k==p else get(k))

    def test_manuscripts_and_kit_selection(self):
        for study in ("transfer","evidence","rice","tiles","space","ratios","routed","seven","vote"):
            root=Path("paper",study)
            short=members((root/"arxiv.zip").read_bytes())
            self.assertEqual(set(short),set(bundle.PAPERS[study]))
            full=members((root/"source.zip").read_bytes())
            for key,data in short.items():
                self.assertEqual(full[key],data)
                self.assertEqual(data,(root/key).read_bytes())
            paths=set((root/"kit.txt").read_text().splitlines())
            self.assertEqual(set(full),set(short)|{"anc/"+k for k in paths}|{"anc/README.txt","anc/LICENSE.txt"})
            for path in paths:
                self.assertEqual(Path(path).read_bytes(),full["anc/"+path])
            for bad in (b"../secrets",b"work/local.txt",b"tests/../other/bad",b"docs/x\ndocs/x"):
                def read(p):
                    if p.endswith("kit.txt"):
                        return bad
                    return (root/Path(p).name).read_bytes()
                with self.assertRaises(ValueError):
                    bundle.manuscript(study,read)
