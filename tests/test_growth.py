from pathlib import Path
import json
import unittest
from algofoundry.grow import materialize, task
from algofoundry.grow_test import field, read
from algofoundry.horizon import teaching_graph
from algofoundry.cactus_compiler import squares
from verification.four import check_case
from verification.horizon import audit
from verification.pair import forced_values


class GrowthTests(unittest.TestCase):
    def test_frozen_programs(self):
        training = read(Path("results/growth"))
        self.assertEqual(training["source"]["initial_ids"][0], 1338)
        self.assertEqual(training["active"][0]["selected"], materialize(196438))
        self.assertEqual(training["active"][1]["selected"], materialize(241438))
        self.assertEqual(training["selected"], materialize(241438))
        self.assertEqual([v["k"] for v in training["active"][:2]], [5, 9])
        self.assertEqual(training["profiles"]["scores_computed"], 473472)

    def test_scale_cutoff(self):
        for k in [5, 9, 16]:
            _, graph = squares(task(3, k))
            a = field(materialize(196438), graph)
            b = field(materialize(241438), graph)
            self.assertEqual(sum(x == max(b) for x in b), 6)
            if k == 5:
                # Closure from the ends is just out of reach at k = 5.
                self.assertEqual(sum(x == max(a) for x in a), 24)
            else:
                self.assertEqual(sum(x == max(a) for x in a), 12*k)

    def test_held_out_mutation(self):
        case = json.loads(Path("results/grow_test/four.json").read_bytes())[0]
        p = case["solutions"]["base"]["program"]
        p["ops"][0][1] = p["ops"][0][0]
        with self.assertRaisesRegex(ValueError, "doubled coefficient"):
            check_case(case, 10)

    def test_wrong_trace(self):
        case = json.loads(Path("results/grow_test/four.json").read_bytes())[-1]
        order = case["solutions"]["base"]["selections"]
        order[0], order[1] = order[1], order[0]
        with self.assertRaisesRegex(ValueError, "schedule disagrees"):
            check_case(case, 16)

    def test_altered_certificate(self):
        record = json.loads(Path("results/grow_test/horizon.json").read_bytes())
        record["H"]["values"]["features"][0][4] = 0
        with self.assertRaisesRegex(ValueError, "wrong signatures"):
            audit(record, verbose=False)

    def test_teacher_sizes(self):
        for r in (0, 1, 2, 5, 8, 9, 10, 17):
            L = 4*((r+6)//4)
            for compact in [True, False]:
                g = teaching_graph(r, compact=compact)
                self.assertEqual(len(g), 9+2*L if compact else 33+4*L)
                self.assertEqual(forced_values(g)[0], 5+L if compact else 17+2*L)

    def test_required_real_scores(self):
        # The two lower-bound heads fail H. Their doubled integer
        # coefficients preserve every comparison, including exact ties.
        for c, outside in [(3, 1), (-8, 2)]:
            model = dict(coefficients=[-14, 2, c, 0],
                         program=dict(degree=2, rounds="until_stable", relation="=",
                                      left="one" if outside == 1 else "degree", right="outside"))
            g = teaching_graph(0)
            best, values = forced_values(g)
            scores = field(model, g)
            self.assertLess(min(y for z,y in zip(scores, values) if z == max(scores)), best)
