"""Direct enumeration of tie orders and nonmonotone path conflicts."""
from itertools import permutations
from random import Random
from unittest import TestCase
from algofoundry.shared_ties import Orders,Trace,contrast,last_first
from algofoundry.trial_curves import TrainingEpisode
from algofoundry.trial_priority import contest


class TieTests(TestCase):
    def test_order_oracle(self):
        rng=Random(523187)
        for size in range(1,8):
            for _ in range(12):
                nodes=range(size)
                hard={(x,y) for x in nodes for y in nodes if rng.randrange(13)==3}
                wants={x:{y for y in nodes if rng.randrange(3)==0}
                       for x in nodes if rng.randrange(3)}
                def value(order):
                    pos={k:i for i,k in enumerate(order)}
                    if any(pos[x]>=pos[y] for x,y in hard):
                        return -1
                    return sum(any(pos[x]<pos[y] for y in ys) for x,ys in wants.items())
                result=last_first(hard,wants)
                best=max(map(value,permutations(nodes)))
                if best==-1:
                    self.assertIsNone(result)
                else:
                    achieved,order=result
                    self.assertEqual(achieved,best)
                    self.assertEqual(value(list(order)+sorted(set(nodes)-set(order))),best)

    def test_incompatible_and_soft_conflicts(self):
        a=Trace((0,1),frozenset({(0,1)}),frozenset(),{})
        b=Trace((1,0),frozenset({(1,0)}),frozenset(),{})
        self.assertIsNone(contrast(a,b))
        left=Trace((0,1),frozenset(),frozenset(),{2:{0},3:{1}})
        right=Trace((1,0),frozenset(),frozenset(),{2:{1},3:{0}})
        self.assertEqual(contrast(left,right)[0],1)
        self.assertEqual(contrast(right,left)[0],1)

    def test_actual_query_loop(self):
        rows=[{"unit":2,"ranges":[[[1,0,1],[4,1,0]],[[3,2,1],[4,1,2]]],
               "features":{"smallest":i,"largest":-i,"spread":0,"mean":0}} for i in range(2)]
        weights=(0,)*16
        for truth in ([[True,True,False],[False,True,True]],
                      [[False,False,False],[True,True,True]],
                      [[False,True,False],[True,True,False]]):
            history=TrainingEpisode(rows,truth,"seed")
            book=Orders(history)
            ans=book.compare(weights,"impact")
            old=sorted(book.items,key=history.rank.__getitem__)
            for policy in (weights,"impact"):
                run=contest(rows,lambda i,j:truth[i][j],policy,seed="seed")
                order=[(i,j) for r in run["history"] for i,j,_ in r["queries"]]
                self.assertEqual(book.replay(policy,old),order)
            deltas=[len(book.replay(weights,p))-len(book.replay("impact",p))
                    for p in permutations(book.items)]
            self.assertEqual((-ans["negative"]["delta"],ans["positive"]["delta"]),(min(deltas),max(deltas)))
