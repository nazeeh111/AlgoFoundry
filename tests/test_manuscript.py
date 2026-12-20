"""Keep finite proof tables synchronized with the actual edge counts."""
import json
from pathlib import Path
import re
import unittest


class EvidenceTable(unittest.TestCase):
    def test_every_latent_branch(self):
        rows = json.loads(Path("results/aggregate/pair-5.json").read_bytes())["tallies"]
        expected = {}
        for b in range(8):
            pair = [table[b*4+2] for table in rows]  # anchor zero, unary 10
            for counts in pair:
                self.assertEqual(counts[3],14)
                self.assertEqual(sum(counts[:3]),22)
            expected[f"{b:03b}"] = [",".join(map(str,q[:3])) for q in pair]
        for doc in ("docs/fold.md","paper/paper.tex"):
            found = {}
            for line in Path(doc).read_text().splitlines():
                cells = re.findall(r"(?<![0-9])(?:[01]{3}|[0-9]+,[0-9]+,[0-9]+)(?![0-9])",line)
                if len(cells)==3 and cells[0] in expected and "," in cells[1]:
                    self.assertNotIn(cells[0],found)
                    found[cells[0]]=cells[1:]
            self.assertEqual(found,expected,doc)
