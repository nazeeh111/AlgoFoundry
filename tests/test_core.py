import copy
import itertools
from pathlib import Path
import random
import subprocess
import unittest

from algofoundry.core import Task, BIN, check, discover, evaluate, plus
from algofoundry.tasks import corpus

PILOT = Path("checkpoints/pilot/pilot.af")


class TestCore(unittest.TestCase):
    def test_line_lower_bound(self):
        for k in range(7):
            task = Task.create(f"p{k}", [[(v, 2, -1) for v in range(2**k)]])
            program, = discover([task])
            self.assertEqual(len(program["ops"]), k)

    def test_faults(self):
        task = Task.create("pair", [[(2, 0, 0), (3, 0, 0)]])
        valid, = discover([task])
        for row in [[1, 0, 1, 0, 0], [0, 0, 0, 0, 0], [0, -1, 1, 0, 0],
                    [0, 0, -1, 0, 0], [0, 0, 1., 0, 0]]:
            program = copy.deepcopy(valid)
            program["ops"][0] = row
            with self.assertRaises(ValueError):
                check(task, program)

    def test_exhaustive_binary_and_shift(self):
        masks = [[[p for j, p in enumerate(itertools.product(range(3), range(2), [0]))
                   if i >> j & 1]] for i in range(1, 64)]
        tasks = [Task.create(f"small-{i}", m) for i, m in enumerate(masks)]
        for task, prog in zip(tasks, discover(tasks, "net", PILOT)):
            for i in range(64):
                def f(p):
                    return (i >> (2 * (p[0]-3) + (p[1]+1))) & 1
                origin = (3, -1, 4)
                expected = sum(f(plus(p, origin)) for p in task.masks[0])
                self.assertEqual(evaluate(prog, f, origin), [expected])

    def test_multiple_outputs(self):
        tasks = corpus(["drop", "walk", "taps", "tiles"], 36, 804)
        rng = random.Random(11)
        field = {}
        def sample(p):
            return field.setdefault(p, rng.randrange(-10**12, 10**12))
        for method in ("greedy", "raw", "random", "look", "net", "rollout"):
            programs = discover(tasks, method, PILOT)
            for t, p in zip(tasks, programs):
                self.assertEqual(evaluate(p, sample), [sum(map(sample, row)) for row in t.masks])
                self.assertEqual(evaluate(p, sample, combine=max),
                                 [max(map(sample, row)) for row in t.masks])

    def test_bad_input(self):
        for data in ("x 0\n", "x 1 2 0 0 0 0 0 0\n", "x 1 5 1 2\n"):
            proc = subprocess.run([str(BIN)], text=True, input=data, capture_output=True)
            self.assertNotEqual(proc.returncode, 0)
