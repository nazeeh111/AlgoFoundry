"""Reject a different self-consistent seed and simulated erased first attempts."""
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
import unittest

from tools import reduction_lock as lock


class ReductionGate(unittest.TestCase):
    def test_fabricated_history(self):
        true, replacement = "a"*40, "b"*40
        def receipt(rev):
            return lock.canonical(dict(branch=lock.REF, origin=lock.ORIGIN, protocol=lock.PLAN,
                                        local=rev, remote=rev, files={"one":"two"}))
        files = {"one":"two"}
        lock.validate(true, true, receipt(true), files)
        with self.assertRaisesRegex(ValueError, "wrong first protocol"):
            lock.validate(replacement, true, receipt(replacement), files)
        with self.assertRaisesRegex(ValueError,"registration mismatch"):
            lock.validate(true, true, receipt(replacement), files)

    def test_rejected_replay_and_partial_failure(self):
        Path("build").mkdir(exist_ok=True)
        with NamedTemporaryFile(prefix="reduction.", dir="build") as handle:
            log = Path(handle.name+".log")
            try:
                with self.assertRaises(KeyboardInterrupt):
                    with lock.attempt("interruption test", log) as emit:
                        emit(["spec","example","foo"])
                        raise KeyboardInterrupt()
                actual = [json.loads(s) for s in log.read_text().splitlines()]
                self.assertEqual(actual,[["begin","interruption test"],["spec","example","foo"],
                                         ["interrupted","KeyboardInterrupt"]])
                saved = log.read_bytes()
                with self.assertRaises(FileExistsError):
                    with lock.attempt("second", log):
                        self.fail("overwrote the first log")
                self.assertEqual(log.read_bytes(), saved)
            finally:
                if log.exists():
                    log.unlink()


if __name__ == "__main__":
    unittest.main()
