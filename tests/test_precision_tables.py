"""Regression checks for the paper. Use the generated report here.
signal-check independently recovers that report from 680 case files.
"""
import json
from pathlib import Path
import unittest

from verification.table_checks import manuscript, opposite_medians, public_docs


class PrecisionTables(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads(Path("results/precision-tables.json").read_text())
        cls.tex=Path("paper/precision/precision.tex").read_text()

    def test_full_scale_crossing(self):
        item=opposite_medians()
        self.assertEqual(item,self.data["median"])
        self.assertLess(item["at_median_ppb"],500_000_000)
        self.assertEqual((item["band_crossing"],item["full_crossing"]),(2103,2147))

    def test_report_and_article(self):
        manuscript(self.tex,self.data)
        public_docs(Path("docs"),self.data)
        for name in ("change","missing","cycle","surface"):
            records=self.data[name]
            target=records["learn-288-101"]["hits"]
            for method,row in records.items():
                with self.subTest(name=name,method=method):
                    self.assertEqual(target,row["hits"]+row["plus"]-row["minus"])
                    self.assertEqual(row["hits"],row["both"]+row["minus"])
                    self.assertEqual(row["hits"]+row["plus"]+row["neither"],
                                     105 if name in ("change","missing") else 90)

    def test_reject_transcription_errors(self):
        for original,changed in (("69&0/3&1/4","69&0/3&1/5"),
                                 ("1,593&3.02","1,693&3.02"),
                                 ("1,593&3.02","1,593&3.03"),
                                 ("200 grids,","270 grids,"),
                                 ("270 wins and 20 ties","200 wins and 20 ties")):
            with self.subTest(original=original):
                self.assertIn(original,self.tex)
                with self.assertRaises(ValueError):
                    manuscript(self.tex.replace(original,changed),self.data)
