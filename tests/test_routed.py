"""Exercise the trained rule on all witnesses and falsify overstrong claims."""
from copy import deepcopy
from itertools import product
from pathlib import Path
from unittest import TestCase
import json

from algofoundry.routed import additive,build,checked,conflict,signatures
from algofoundry.routed_tree import compile_tree,execute
from bench.routed_train import trial,obstruction,discover,pool
from verification.routed import (archive,errors,policies,ranks,realize,report,universe,LEFT,RIGHT)
from verification.routed_interventions import separation


def book(triple):
    return additive([{-x,x} for x in triple])


class Routed(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy=json.loads(Path("model/routed.json").read_bytes())
        cls.data=archive()
        cls.pairs=universe()

    def test_read_only_selected_sets(self):
        letters=book([3,1,1])
        used=[]
        def get(i):
            self.assertNotIn(i,used)
            used.append(i)
            return letters[i]
        result=build(self.policy,get)
        self.assertEqual(used,[0,1,2,3,4])
        self.assertEqual(result.select([0,1,0]),1)
        self.assertEqual(result.select(iter([0,0,0,-1])),3)
        self.assertEqual(result.select([0,3,2]),1)
        self.assertEqual(result.select([0]*1024+[1]),1024)
        with self.assertRaises(ValueError):
            result.select([0,0,0])
        with self.assertRaises(ValueError):
            result.select([0,1])

    def test_universal_program_on_every_realizable_pair(self):
        self.assertEqual(len(self.pairs),752)
        for x,y in self.pairs:
            alphabet,location,observed=realize(x,y)
            masks=signatures(alphabet)
            self.assertEqual((masks[8],masks[9]),(x,y))
            self.assertTrue(location[0]&1)
            self.assertIsNone(conflict(alphabet))
            self.assertFalse(any(all(alphabet[i]&alphabet[j] for i,j in zip(a,b,strict=True))
                                 for a in LEFT for b in RIGHT))
            decoder=checked(self.policy,alphabet)
            self.assertEqual(decoder.select(observed),0)
            self.assertEqual(decoder.select(reversed(observed)),2)
            self.assertEqual(decoder.select([next(iter(alphabet[0]))]*6+list(observed)),6)

    def test_all_small_signed_assignments(self):
        seen=0
        for triple in product(range(1,5),repeat=3):
            alphabet=book(triple)
            collision=conflict(alphabet)
            record=trial(triple)
            self.assertEqual(collision is None,"edges" in record)
            if collision is not None:
                left,right,obs=collision
                for assignment in (left,right):
                    self.assertTrue(all(x in alphabet[j] for x,j in zip(obs,assignment,strict=True)))
                    self.assertEqual(sum(assignment),7)
                self.assertNotEqual(left[0]&1,right[0]&1)
                with self.assertRaises(ValueError):
                    checked(self.policy,alphabet)
                continue
            seen+=1
            decoder=checked(self.policy,alphabet)
            for n in (3,4):
                for sites in product(range(n),repeat=3):
                    for signs in product((-1,1),repeat=3):
                        observed=[0]*n
                        for i,s,v in zip(sites,signs,triple,strict=True):
                            observed[i]+=s*v
                        self.assertEqual(decoder.select(observed),sites[0])
        self.assertEqual(seen,22)

    def test_joint_conflict_without_any_local_swap(self):
        table=[{str(i)} for i in range(8)]
        table[3].add("2")
        table[5].add("4")
        for a,b,c in LEFT:
            self.assertFalse(table[a]&table[b])
        self.assertEqual(conflict(table)[:2],((3,4,0),(2,5,0)))
        with self.assertRaises(ValueError):
            checked(self.policy,table)

    def test_training_trace_rejects_mutations(self):
        for tag in ("update","timing","rejection","collision","observation"):
            data=deepcopy(self.data)
            history=data["search"]["final"]
            if tag=="update":
                history["rounds"][-1][2][-1][3][0]+=1
            elif tag=="timing":
                history["groups"]=[2]
            elif tag=="rejection":
                history["rounds"][0][2][0]=3
            elif tag=="collision":
                data["blocks"][0][0]["collision"][0][1]+=1
            else:
                task=next(x for x in data["blocks"][0] if "edges" in x)
                task["edges"][0][-1][2]+=1
            with self.subTest(mutation=tag),self.assertRaises(ArithmeticError):
                policies(data)

    def test_critical_comparison(self):
        table=book([3,1,1])
        masks=signatures(table)
        self.assertEqual((masks[1],masks[0]),(148,65))
        for name in ("no_replay","final_alone","fixed_3"):
            policy=self.data["policies"][name]
            self.assertEqual(errors(policy["weights"],self.pairs),
                             [[148,1],[148,65],[212,1],[212,65]])
            with self.assertRaises(ValueError):
                checked(policy,table)
        self.assertEqual(self.data["policies"]["pooled"],self.policy)
        self.assertEqual(self.data["policies"]["middle_last"],self.policy)
        self.assertEqual(errors(self.policy["weights"],self.pairs),[])

    def test_all_masks_and_level_counts(self):
        result=report(self.data)
        self.assertEqual(result["minimum"],[31,47,55,59,93,117,174,186])
        self.assertEqual(result["feasible"],32)
        self.assertEqual(result["drift"],["221","223","245","247"])
        self.assertEqual(result["valid"],22)
        self.assertEqual(result["differences"],409)
        self.assertEqual(len(result["basis"]),41)
        self.assertEqual(separation(self.pairs),4)
        for m in range(256):
            r=ranks(m,self.pairs)
            self.assertEqual(r is None,bool(obstruction(m,self.pairs)))
            if m in (31,63):
                h,k,tree=compile_tree(r,m)
                self.assertEqual(h,4)
                self.assertEqual(k,5 if m==31 else 6)
                for x,y in self.pairs:
                    def score(v):
                        return execute(tree,lambda b:v>>b&1)
                    self.assertGreater(score(x),score(y))

    def test_representation_vs_fresh_fit(self):
        # Three examples force a linear score with the supplied mask.
        # They leave an empirical shortcut if the mask itself is searched.
        pairs=pool([trial(t) for t in [(2,1,4),(2,4,1),(3,1,1)]])
        p,_=discover(pairs,[0]*8,[31])
        self.assertFalse(errors(p["weights"],self.pairs))
        self.assertIsNotNone(ranks(170,pairs))
        self.assertIsNone(ranks(170,self.pairs))

    def test_malformed(self):
        for bad in ([],[set()]*8,[{0,1}]+[{2}]*7):
            with self.assertRaises(ValueError):
                checked(self.policy,bad)
        for bad in (True,0,1,5.0):
            with self.assertRaises(ValueError):
                additive([[1],[2],[4]],bad)
        for model in ({**self.policy,"mask":0},{**self.policy,"weights":[True]*8},
                      {**self.policy,"subsets":["A"]*8}):
            with self.assertRaises(ValueError):
                checked(model,book((3,1,1)))
        with self.assertRaises(ValueError):
            compile_tree({2:1},1)

    def test_four_event_limit(self):
        target=10
        other=[1,5,8]
        sums={sum(v) for v in product(*[(-x,x) for x in other])}
        positive={target+x for x in sums}
        negative={-target+x for x in sums}
        self.assertFalse(positive&negative)
        examples={}
        for loc in product(range(3),repeat=4):
            for signs in product((-1,1),repeat=4):
                obs=[0]*3
                for t,h,d in zip(loc,signs,[target,*other],strict=True):
                    obs[t]+=h*d
                def matches(x):
                    return (x in positive)==(sum(obs) in positive)
                self.assertEqual([j for j,v in enumerate(obs) if matches(2*v-sum(obs))],[loc[0]])
                examples[tuple(obs)]=loc[0]
        self.assertEqual(examples[1,5,0],0)
        self.assertEqual(examples[1,5,8],1)
