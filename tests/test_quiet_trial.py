"""Exposed fixtures. No registered test draw is made here."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import Mock, patch
import json

from bench import quiet_panel
from bench.quiet_agents import POLICIES, prepare, private_programs, run, storage
from algofoundry.quiet_rank import PROGRAMS, dot, valid
from bench.quiet_panel import aggregate, check_row, episode
from bench.quiet_targets import FAMILIES, compatible, directions, feedback_order, generate
from tools import quiet_lock as lock
from verification.quiet_panel import audit, orders, satisfying, witnesses, static_sizes
from verification.quiet_prior import lessons
from verification.quiet_worlds import collision
from verification.routed_quiet import read


class TrialTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.resources = prepare()
        cls.ranks = orders()
        train = {ds for block in lessons(read()[1]) for _,ds in block}
        cls.archive = [(frozenset(ds),satisfying(ds)) for ds in train]

    def toy(self,groups):
        key = ("fixture",4,0)
        book = dict(key=key,groups=groups,silent=0)
        scope = directions(book)
        sequence = feedback_order("fixture",key,scope)
        row = json.loads(lock.line(episode(book,sequence,self.resources,0)))
        return key,row

    def inspect(self,key,row):
        return audit(row,key,"fixture",self.ranks,self.archive)

    def test_explicit_books_and_public_contract(self):
        for groups in ([(2,11),(4,7),(8,13)],[(2,3)],[(2,7)],
                       [(2,11),(4,5),(8,15)],[(2,7,11)],[(14,3,5)]):
            key,row = self.toy(groups)
            ds,costs = self.inspect(key,row)
            self.assertEqual(len(costs),len(POLICIES))
            self.assertEqual(len(ds),len(row["feedback"]))
            check_row(row,deepcopy(row))
            summary = aggregate([row,row])
            self.assertEqual(summary["unique"],1)
            self.assertEqual(summary["metrics"]["all"]["n"],2)
            self.assertFalse(summary["passed"])
        self.assertFalse(compatible([(2,3),(4,5)],0))

    def test_exposed_nine_event_generator_fixtures(self):
        # The scored experiment has five to eight events. Check instrument
        # mechanics on larger fixtures without running a controller.
        for family in FAMILIES:
            key = (family,9,2)
            item = generate("public-generator-fixture",key)
            self.assertEqual(item,generate("public-generator-fixture",key))
            self.assertFalse(collision(dict(enumerate(item["groups"])),[item["silent"]]))
            self.assertEqual(directions(item),sorted(witnesses(item)[1]))

    def test_changed_proposal_reply_and_termination(self):
        key,row = self.toy([(2,3)])
        self.inspect(key,row)
        self.assertGreater(len(row["runs"][0][1]),1)
        for field,reason in ((0,"wrong proposal"),(1,"incorrect verifier"),(2,"premature stop")):
            broken = deepcopy(row)
            attempt = broken["runs"][0][1]
            if field==2:
                del attempt[1:]
            else:
                attempt[0][field] = -1
            with self.assertRaisesRegex(ArithmeticError,reason):
                self.inspect(key,broken)
            with self.assertRaisesRegex(ValueError,"difference"):
                check_row(row,broken)
        bad = deepcopy(row)
        bad["solutions"] += 1
        with self.assertRaisesRegex(ArithmeticError,"library ceiling"):
            self.inspect(key,bad)

    def test_invalid_registration(self):
        reg = Mock()
        reg.read_bytes.return_value = lock.line(dict(plan="a"*40))
        with patch.object(lock,"REG",reg),patch.object(lock,"receipt",return_value={"plan":"b"*40}):
            with self.assertRaisesRegex(ValueError,"drift"):
                lock.offline()

    def test_two_checkpoints_can_be_distinguished(self):
        # This book is excluded from primary scoring.
        book = dict(key=("fixture",5,0),groups=[(2,6,7),(8,11)],silent=0)
        ds = directions(book)
        self.assertTrue(compatible(book["groups"],0))
        self.assertEqual(valid(ds).bit_count(),8)
        first = (0,0,0,1,0,0)
        self.assertIn(first,ds)
        def oracle(w):
            return next((d for d in [first,*ds] if dot(d,w)<=0),None)
        paths = [run(p,oracle,self.resources) for p in ("after4","last")]
        self.assertEqual([status for _,status in paths],["solved","solved"])
        self.assertEqual([len(p) for p,_ in paths],[3,4])
        self.assertNotEqual(paths[0][0][1],paths[1][0][1])
        self.assertEqual(private_programs().bit_count(),644)
        self.assertEqual(storage(self.resources),static_sizes())
        print("Discriminating fixture",[[PROGRAMS[j] for j,_ in p] for p,_ in paths])
        print("Logical bytes",storage(self.resources))

    def test_complete_replay_and_truncation(self):
        key,row = self.toy([(2,3)])
        header = lock.line(dict(seed="fixture",policies=POLICIES,subjects=1,
                                limit=8,setup_ns=[1,1],bytes=storage(self.resources)))
        journal,summary = Mock(),Mock()
        journal.read_bytes.return_value = header+lock.line(row)
        summary.read_bytes.return_value = lock.line(aggregate([row]))
        with patch.object(lock,"JOURNAL",journal),patch.object(lock,"SUMMARY",summary), \
             patch.object(lock,"offline",return_value="fixture"), \
             patch.object(quiet_panel,"setup",return_value=(self.resources,[2,2])), \
             patch.object(quiet_panel,"generate",return_value=row["book"]), \
             patch.object(quiet_panel,"roster",return_value=[key]),patch("builtins.print"):
            quiet_panel.execute()
            journal.read_bytes.return_value = header
            with self.assertRaisesRegex(ValueError,"journal length"):
                quiet_panel.execute()
            journal.open.assert_not_called()
            summary.open.assert_not_called()
