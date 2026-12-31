"""Falsification checks for the learned one-step rule and its certificates."""
from copy import deepcopy
from fractions import Fraction
from itertools import product
from pathlib import Path
from unittest import TestCase
import json

from algofoundry import quiet_balance as deploy
from bench.balance_fit import transfer, fit
from bench.quiet_targets import directions
from verification import quiet_balance as proof
from verification import balance_face as face
from verification.balance_sources import constraints, DIRECTIONS
from verification.quiet_game import DELTA, concrete, read, solutions
from verification.quiet_prior import ACTIONS, positive


class BalanceTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = deploy.problem()
        cls.warm, cls.history = fit()
        cls.late = transfer([0]*75, cls.history["stages"][-1]["counts"])
        cls.data = proof.load(proof.PROOF, proof.DIGEST)

    def test_one_step_moves_match_at_every_learned_state(self):
        menu, root, masks = proof.universe()
        self.assertEqual(menu, self.game.menu)
        self.assertEqual(masks, {DIRECTIONS[d]: code for d, code in self.game.support.items()})
        self.assertEqual(self.warm, deploy.load())
        todo, seen = [root], set()
        for s in todo:
            j, value = self.warm.choose(s)
            cap, options = proof.best(s, 2, ((1 << 16, 1), (1 << 26, -1)))
            self.assertEqual((j, value), (proof.earliest(options), cap))
            seen.add(s)
            for d, support in masks.items():
                child = s & support
                if child and child not in seen and not positive(ACTIONS[j], DELTA[d]):
                    self.assertLess(child.bit_count(), s.bit_count())
                    seen.add(child)
                    todo.append(child)
        self.assertEqual(len(seen), 883)

    def test_all_single_earlier_lessons(self):
        late = self.history["stages"][-1]["counts"]
        influence = []
        for row in self.history["stages"][:2]:
            for address, encoded in row["updates"]:
                prior = [(int(encoded, 16) >> j) & 1 for j in range(75)]
                learned = transfer(prior, late)
                self.assertIn(learned, (self.late, self.warm))
                if learned == self.warm:
                    influence.append([row["n"], address])
        self.assertEqual(len(influence), 5)
        self.assertIn([3, 32], influence)  # (3, 1, 1)
        self.assertFalse(all(positive(ACTIONS[8444], d) for d in constraints((3, 1, 1))))
        self.assertEqual(sum(abs(Fraction(m, 150)-Fraction(1, 75))
                             for m in self.warm.mass)/2, Fraction(1, 150))

    def test_wrong_replies_and_degenerate_weights(self):
        with self.assertRaises(ValueError):
            deploy.Prior((1,)*74+(0,))
        with self.assertRaises(ValueError):
            deploy.Prior((1,)*74+(True,))
        with self.assertRaises(ValueError):
            deploy.load(Path("results/routed/balance.json"))
        for d in ((0,)*5, (3,)*6, (False,)*6, (1, 0, 0, 0, 0, 0)):
            with self.assertRaisesRegex(ValueError, "invalid reply"):
                self.warm.search(lambda w: d)
        cycle = {"key": ("cycle", 4, 0), "groups": [(2, 11), (4, 7), (8, 13)], "silent": 0}
        required = directions(cycle)
        decision = self.warm.search(lambda w: next((d for d in required if not positive(w, d)), None))
        self.assertFalse(decision.solved)
        self.assertLessEqual(len(decision.history), 7)

    def test_worst_case_not_pointwise_dominance(self):
        books = read()[1]["books"]
        for i, order, lengths in [(13, [280, 317, 316, 279, 352], (2, 6)),
                                  (61, [467, 568, 256, 295, 576, 291], (7, 3))]:
            target = concrete(books[i])
            complete = order+sorted(target-set(order))
            def verify(w):
                return next((DELTA[d] for d in complete if not positive(w, DELTA[d])), None)
            actual = [policy.search(verify) for policy in (self.late, self.warm)]
            self.assertTrue(all(x.solved for x in actual))
            self.assertEqual(tuple(len(x.history) for x in actual), lengths)

    def test_each_real_obstruction_can_be_rejected_if_corrupted(self):
        self.assertEqual(len(proof.audit_proof(self.data)), 212)
        for mutation in ("cycle", "incomplete", "wrong book"):
            bad = deepcopy(self.data)
            branch = bad["nodes"][bad["root"]]
            if mutation == "cycle":
                branch[0][1] = bad["root"]
            elif mutation == "incomplete":
                branch.clear()
            else:
                bad["books"][0] = []
            with self.assertRaises(ArithmeticError):
                proof.audit_proof(bad)

    def test_mixture_failure_is_real(self):
        # These rational representatives are in the two open halves and at
        # the midpoint. Larger denominators check behavior near the endpoints.
        for k in (1, 25, 50, 75, 99):
            mass = [200]*75
            mass[16] += 100
            mass[10] -= 100-k
            mass[28] -= k
            case = self.data["examples"]["left" if k < 50 else "right"]
            targets = concrete(case["groups"])
            self.assertTrue(solutions(targets))
            order = case["leading"] + sorted(targets-set(case["leading"]))
            ans = deploy.Prior(tuple(mass)).search(
                lambda w: next((DELTA[d] for d in order if not positive(w, DELTA[d])), None))
            self.assertTrue(ans.solved)
            self.assertEqual(len(ans.history), 8)

    def test_four_constraints_alone(self):
        labels = constraints((5, 3, 3, 4))
        core = [DELTA[d] for d in (318, 352, 368, 579)]
        self.assertTrue(set(core) <= labels)
        self.assertEqual([i for i, w in enumerate(ACTIONS)
                          if all(positive(w, d) for d in core)], [8444])
        self.assertTrue(all(positive(ACTIONS[8444], d) for d in labels))

    def test_continuous_boundary_and_all_four_terminal_books(self):
        books = json.loads(face.BOOKS.read_bytes())
        face.obstruction(books)
        bad = deepcopy(books)
        bad[0]["replies"][1] = bad[0]["replies"][0]
        with self.assertRaisesRegex(ArithmeticError, "isolated rejection"):
            face.obstruction(bad)
        for row in books:
            j = row["winner"]
            ds = concrete(row["groups"])
            self.assertTrue(set(face.PREFIX) <= ds)
            accepted = ACTIONS[self.game.menu[j]]
            self.assertTrue(all(positive(accepted, DELTA[z]) for z in ds))

    def test_affine_comparison_against_explicit_vertices(self):
        plus, minus = proof.boundary()
        states = (self.game.initial, *(self.game.support[DELTA[j]] for j in face.PREFIX))
        for state in states:
            stripped = [(n, v & (face.face()[0] | face.face()[1]))
                        for v, n, _ in proof.children(state)]
            for x, y in zip(stripped, stripped[1:]):
                def value(t, i, j):
                    return 2*t[0] + ((t[1] >> i) & 1) - ((t[1] >> j) & 1)
                self.assertEqual(face.least_difference(x, y), min(
                    value(x, i, j)-value(y, i, j) for i, j in product(plus, minus)))

    def test_boundary_sensitive_to_donor_and_invariant_to_gain(self):
        plus, minus = proof.boundary()
        state = self.game.support[DELTA[401]] & self.game.support[DELTA[316]]
        # Include all ties on the two critical inequalities on a small grid.
        from itertools import combinations_with_replacement
        for donors in combinations_with_replacement(minus, 3):
            for i in plus:
                mass = [6]*75
                mass[i] += 3
                for j in donors:
                    mass[j] -= 1
                model = deploy.Prior(tuple(mass))
                count = donors.count
                good = (count(20) >= count(28) + count(53)
                        or count(32) >= count(10) + count(53))
                self.assertEqual(model.choose(state)[0], 8432 if good else 11316)
