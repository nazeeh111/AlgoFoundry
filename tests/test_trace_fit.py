"""Counterfactual completion tests with no dependency on the filter model."""
from itertools import product
from random import Random
from unittest import TestCase

from algofoundry.trace_fit import Box, Minimum, Trial, encode, learn, minimum, point, windows, winners


def table(rng, depth):
    def random_line():
        return (rng.randrange(-3, 4), rng.randrange(-3, 4))
    scores = {p: random_line() for j in range(depth) for p in product((0, 1), repeat=j)}
    out = {}
    for path in product((0, 1), repeat=depth):
        ok = rng.random() < .4
        rank = () if ok else tuple(random_line() for _ in path)
        out[path] = Trial(path, tuple(scores[path[:j]] for j in range(depth)), ok, rank)
    return out


def run(row, top, x, y):
    # Walk the entire observed tree using direct score comparisons.
    h = len(next(iter(row)))
    def linear(pair, t):
        a, b = pair
        return top*a+t*(b-a)
    def walk(flip):
        p = ()
        for j in range(h):
            at = row[p+(0,)*(h-j)].scores[j]
            p += (int((linear(at, x) > 0) != (j == flip)),)
        return row[p]
    first = walk(None)
    if first.success:
        return [first]
    cost = [linear(z, y) for z in first.repair]
    return [first, walk(cost.index(max(cost)))]


def expected(points):
    loss = min(t[0] for t in points)
    eligible = [t for t in points if t[0] == loss]
    _, least, x, y = min(eligible)
    return Minimum(loss, least, max(q[1] for q in eligible), sum(q[1] for q in eligible),
                   len(eligible), x, y)


class TraceTests(TestCase):
    def test_intersections_exhaustive(self):
        lines = list(product((-1, 0, 1), repeat=2))
        for h in (1, 2, 3):
            for scores in product(lines, repeat=h):
                for path in product((0, 1), repeat=h):
                    r = Trial(path, scores, True)
                    win, alt = windows(r, 4)
                    self.assertLessEqual(len(alt), 2)
                    for t in range(5):
                        bits = [int(a*(4-t)+b*t > 0) for a,b in scores]
                        diff = [j for j, b in enumerate(bits) if b != path[j]]
                        self.assertEqual(not diff, bool(win and win[0] <= t <= win[1]))
                        self.assertEqual(diff if len(diff)==1 else [],
                                         [j for j,l,u in alt if l <= t <= u])

    def test_rank_envelopes(self):
        rng = Random(513331)
        for _ in range(500):
            top = rng.randint(1, 19)
            v = tuple((rng.randint(-4, 4), rng.randint(-4, 4)) for _ in range(rng.randint(1, 55)))
            w = winners(v, top)
            for x in range(top+1):
                s = [a*top+(b-a)*x for a,b in v]
                self.assertEqual([s.index(max(s))], [j for j,(a,b) in w.items() if a <= x <= b])

    def test_weighted_sweep(self):
        rng = Random(118051)
        for _ in range(100):
            top = rng.randint(1, 18)
            def interval():
                return sorted(rng.choices(range(top+1), k=2))
            boxes = [Box(*interval(), *interval(), rng.randrange(-5,6), rng.randrange(-5,6))
                     for _ in range(rng.randint(0,65))]
            true = [(*point(boxes, x, y), x, y) for x,y in product(range(top+1), repeat=2)]
            self.assertEqual(minimum(boxes, top), expected(true))
        m = 10**80
        self.assertEqual(minimum([Box(m,m,0,m,-8,5)], m), Minimum(-8,5,5,5*(m+1),m+1,m,0))

    def test_partial_logs(self):
        rng = Random(11)
        for _ in range(180):
            tree = table(rng, rng.randrange(1, 7))
            top = rng.randrange(1, 14)
            sample = {k for k in tree if rng.random() < .5}
            observed = [tree[k] for k in sample]
            regions = encode(observed, top)
            for x,y in product(range(top+1), repeat=2):
                transcript = run(tree, top, x, y)
                first = transcript[0]
                known = int(all(a.path in sample for a in transcript))
                loss = (sum(not a.success for a in transcript if a.path in sample)
                        if first.path in sample else 0)
                self.assertEqual(point(regions, x, y), (loss, known))

    def test_all_ties_resolved(self):
        rng = Random(9176)
        for _ in range(90):
            top = rng.randrange(1, 11)
            trees = [table(rng, rng.randint(1, 6)) for i in range(rng.randint(1, 9))]
            books = [{k:v for k,v in tree.items() if rng.random()<.1} for tree in trees]
            start = sum(map(len, books))
            def ask(i, x, y):
                return run(trees[i], top, x, y)
            cert, history = learn(books, ask, top)
            self.assertEqual(sum(map(len, books))-start, sum(s["fresh"] for s in history))
            self.assertEqual(history[-1]["fresh"], 0)
            self.assertTrue(all(a["loss"] <= b["loss"] for a,b in zip(history, history[1:])))
            brute = []
            for x,y in product(range(top+1), repeat=2):
                queried = [ask(i,x,y) for i in range(len(trees))]
                loss = sum(not r.success for pair in queried for r in pair)
                if loss == cert.loss:
                    self.assertTrue(all(r.path in books[i] for i,p in enumerate(queried) for r in p))
                brute.append((loss,len(trees),x,y))
            self.assertEqual(cert, expected(brute))

    def test_refuse_contradictions(self):
        a = Trial((0,), ((-1,1),), True)
        b = Trial((1,), ((0,1),), True)
        with self.assertRaises(ValueError):
            encode([a,b])
        with self.assertRaises(ValueError):
            encode([a,Trial((0,), ((-1,1),), False, ((1,1),))])
        with self.assertRaises(ValueError):
            learn([{}], lambda i,x,y:[b])
        with self.assertRaises(ValueError):
            minimum([Box(1,0,0,2,1,1)])


class DeletionTests(TestCase):
    def test_leave_one_out_exhaustive(self):
        from algofoundry.deletions import refits, resolve
        rng = Random(741661)
        for _ in range(85):
            top = rng.randint(1, 12)
            n = rng.randint(1, 10)
            rows = [table(rng, rng.randint(1, 5)) for i in range(n+3)]
            src = rows[:n]
            hold = rows[n:]
            def ask(i,x,y):
                return run(src[i], top, x, y)
            books = [{k:v for k,v in tree.items() if rng.random()<.23} for tree in src]
            pre = refits([encode(b.values(), top) for b in books], top)
            results, log = resolve(books, ask, top)
            self.assertEqual(0,log[-1]["fresh"])
            complete = [encode(row.values(), top) for row in src]
            external = [encode(row.values(), top) for row in hold]
            self.assertEqual(results, refits(complete, top, settled=True))
            test = refits([encode(b.values(), top) for b in books], top, target=external)
            def losses(x,y):
                return [sum(not r.success for r in run(row,top,x,y)) for row in rows]
            data = [(losses(x,y),x,y) for x,y in product(range(top+1), repeat=2)]
            for i,fit in enumerate(test):
                if pre[i].unresolved is None:
                    self.assertEqual(pre[i],results[i])
                self.assertIsNone(fit.unresolved)
                def own(a):
                    return a[i-1] if i else 0
                check = [(sum(a[:n])-own(a),x,y,own(a),sum(a[n:])) for a,x,y in data]
                value,x,y,loss,_ = min(check)
                tied = [z for z in check if z[0]==value]
                self.assertEqual((fit.loss,fit.chosen,fit.omitted_loss), (value,(x,y),loss if i else None))
                self.assertEqual(fit.counts,tuple(sum(z[3]==j for z in tied) for j in range(3)))
                self.assertEqual(fit.external,(min(z[4] for z in tied),max(z[4] for z in tied)))

    def test_capping_and_incomplete_log(self):
        from algofoundry.trace_fit import observe
        rng = Random(4147)
        early = 0
        for _ in range(50):
            trees = [table(rng, rng.randint(2,5)) for i in range(10)]
            def ask(i,x,y):
                yield from run(trees[i],13,x,y)
            groups = [encode(t.values(),13) for t in trees]
            truth = minimum((b for g in groups for b in g),13)
            records = [{} for _ in trees]
            capped,log = learn(records, ask,13,capped=True)
            self.assertEqual(capped,truth)
            early += sum(s["requested"] < len(trees)-s["least"] for s in log)
        self.assertGreater(early,0)
        first = Trial((0,), ((0,1),), False, ((1,1),))
        stored = {}
        with self.assertRaises(ValueError):
            observe(stored,[first],0,0,5)
        self.assertFalse(stored)
        def one():
            yield first
            self.fail("a capped search requested another result")
        boxes,cnt = observe(stored,one(),0,0,5,cap=0)
        self.assertEqual((cnt,point(boxes,0,0)),(1,(1,0)))

    def test_delete_caps_never_cut_an_optimal_tie(self):
        from algofoundry.close_deletions import close
        from algofoundry.deletions import refits
        rng=Random(412051)
        for _ in range(80):
            trees=[table(rng,rng.randint(1,5)) for i in range(12)]
            records=[{} for row in trees]
            def ask(i,x,y):
                yield from run(trees[i],9,x,y)
            with self.assertRaises(ValueError):
                close(records,ask,9)
            learn(records,ask,9,capped=True)
            observed,history=close(records,ask,9)
            full=[encode(t.values(),9) for t in trees]
            self.assertEqual(refits(full,9,settled=True),observed)
            self.assertEqual(history[-1]["witnesses"],[])
