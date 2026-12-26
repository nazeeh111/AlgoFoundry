"""Density ties, debits and receipts on adversarial nested prerequisites."""
from unittest import TestCase
from verification.cover_steps import profiles,replay


class CoverMoves(TestCase):
    def test_already_credited_first_unit(self):
        # Row zero needs two units, row one needs one. Row two (bit 4)
        # belongs to a later separation round and must not be charged.
        first=profiles({frozenset({3}):(5,0),frozenset({3,4}):(0,5)})
        second=profiles({frozenset({7}):(2,2)})
        plan=dict(steps=[[0,[3],1,2],[1,[7],1,1],[0,[4],1,0]],
                  rounds=3,paid=3,demand=3)
        for single in (True,False):
            selected,_=replay([first,second],[2,1],plan,single)
            self.assertEqual(selected,[3,4,7])

    def test_detect_better_group(self):
        a=profiles({frozenset({2}):(1,0),frozenset({2,3}):(2,1)})
        other=profiles({frozenset({9}):(4,0)})
        plan=dict(steps=[[1,[9],1,3],[0,[2],1,2],[0,[3],2,0]],rounds=3,paid=3,demand=4)
        self.assertEqual(replay([a,other],[2,1,1],plan,True)[0],[2,3,9])
        with self.assertRaisesRegex(ValueError,"higher density"):
            replay([a,other],[2,1,1],plan,False)
        optimum=dict(steps=[[0,[2,3],3,1],[1,[9],1,0]],rounds=2,paid=3,demand=4)
        self.assertEqual(replay([a,other],[2,1,1],optimum,False)[0],[2,3,9])
        optimum["steps"][0][-1]=0
        with self.assertRaisesRegex(ValueError,"incorrect greedy gain"):
            replay([a,other],[2,1,1],optimum,False)
