from unittest import TestCase

from algofoundry.routed_sum import folded, signed


class MergedReadings(TestCase):
    def test_local_cycle(self):
        values = (10, 1, 5, 8)
        for program in (signed(values), folded([(-a, a) for a in values])):
            self.assertEqual(program.select([1, 5, 0]), 0)
            self.assertEqual(program.select([1, 5, 8]), 1)
            self.assertEqual(program.select(iter([8, 1, 5, 0, 0])), 2)

    def test_even_obstruction(self):
        # At modulus ten, +2 -1 and -4 yield the same readings as +1 and +2 +4.
        self.assertIsNone(signed([2, 1, 4], 10))
        self.assertIsNone(folded([(-2, 2), (-1, 1), (-4, 4)], 10))
        self.assertIsNotNone(signed([2, 1, 4]))
        self.assertIsNotNone(signed([2, 1, 4], 11))

    def test_even_mark(self):
        # The two signs of 2 coincide. A test based on detecting that sign would fail.
        program = signed([2, 1], 4)
        self.assertEqual(program.select([2, -1]), 0)
        self.assertEqual(program.select([0, 1]), 1)
        self.assertEqual(program.select([0, 3]), 1)

    def test_both_halves_for_same_total(self):
        # Both totals reduce to seven. The first needs k=0 and the second k=6.
        program = signed(iter([1, 2, 4]), 12)
        self.assertEqual(program.select([5, 2, 0]), 0)
        self.assertEqual(program.select([11, 8, 0]), 0)

    def test_repeated_residues_from_stream(self):
        program = folded([[1], (3*k for k in range(1, 1001))], 3)
        self.assertEqual(program.pairs, {(1, 0)})
        self.assertEqual(program.select(iter([0, 0, 1])), 2)

    def test_unbounded_integer_and_large_shift(self):
        v = 10**80
        values = [v+2, 1, 5, 8]
        self.assertEqual(signed(values).select([1, v-3, 8]), 1)
        self.assertEqual(signed([2, 1], 4).select([v, 1-v]), 1)
        self.assertIsNone(folded([(0, 1)]))
        self.assertIsNone(signed([14], 7))

    def test_arguments(self):
        for invoke in (lambda: folded([]), lambda: folded([[1], []]), lambda: signed([]),
                       lambda: signed([True]), lambda: signed([0]), lambda: signed([3], 1),
                       lambda: folded([[1.0]]), lambda: signed([1]).select((1,)),
                       lambda: signed([1]).select((0, False)), lambda: signed([1]).select((0, 0))):
            with self.assertRaises(ValueError):
                invoke()
