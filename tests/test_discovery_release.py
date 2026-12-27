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

    def test_manuscripts_and_kit_selection(self):
        for study in ("transfer","evidence","rice","tiles"):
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
