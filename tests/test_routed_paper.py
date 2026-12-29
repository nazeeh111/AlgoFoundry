"""Mutation checks use copies in memory. All current files must pass first."""
from unittest import TestCase
from unittest.mock import patch

from verification import routed_paper as audit


class Reporting(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.blob = audit.registration()
        cls.tex = audit.source()
        audit.verify_tables(cls.tex, cls.blob)

    def test_reject_changed_manuscript(self):
        for line, verifier in [
            ("$(20,1)$ & $c+e-a$", audit.lessons),
            ("Through 4 & 31 & 164 & 44 & 0 & 0", audit.training),
            ("Second teacher & $20>1$ & 57 & 1450 & 0", audit.training),
            ("2 & $3/2$ or ordinary & 68", audit.streams),
            ("Latest task only & 24 & 15360 & 1080", audit.streams),
            ("170 & $(8,176),(32,140)", audit.streams),
            ("4 & 864 & 44 & 164 & 57 & 1218", audit.streams),
            ("Final & 2924 & 2882", lambda t: audit.outcomes(t, self.blob)),
            ("Layers 02 & 23 & 23 & 3 & 2", audit.applications),
            ("1.148 & 1.150", audit.applications),
        ]:
            with self.subTest(row=line):
                self.assertEqual(self.tex.count(line), 1)
                with self.assertRaises(ArithmeticError):
                    verifier(self.tex.replace(line, line+"9"))

    def test_failed_registration_blocks_generation(self):
        with patch.object(audit, "RECEIPT", "0"*64), patch.object(audit.experiment, "existing") as read:
            with self.assertRaisesRegex(ArithmeticError, "protocol receipt"):
                audit.registration()
            read.assert_not_called()

    def test_deployed_hash_required(self):
        with self.assertRaisesRegex(ArithmeticError, "deployed model"):
            audit.training(self.tex.replace(audit.DECODER, "0"*64))
