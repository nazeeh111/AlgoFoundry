"""Post-trial sensitivity analysis. No new subjects or changes to the journal."""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json
import sys
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from algofoundry.quiet_game import load as controller
from algofoundry.quiet_rank import dot, PROGRAMS
from algofoundry.routed import require
from bench.quiet_game import CODES
from bench.quiet_agents import run,prepare,POLICIES
from bench.routed_train import pack

ROOT = Path("results/quiet")
OUTPUT = Path("results/routed/game-orders.zlib")
NAMES = ("after3","after4","last","frequency","memory")
GAMES = ("game_trained","game_frequency","game_simple")
LABELS = {w:i for i,w in enumerate(PROGRAMS)}


def primary(rows):
    exposed = json.loads((ROOT/"exposed.json").read_bytes())
    seen = {tuple(ds) for section in exposed.values() for ds in section}
    for i,record in enumerate(rows,1):
        key = tuple(sorted(record["feedback"]))
        if key not in seen and record["solutions"]>0:
            yield i,record
        seen.add(key)


class Fork(Exception):
    """A verifier needs one more reply to specify this path."""


def probability(minima):
    """A uniform random order, shared by every call within one search.

    Each condition specifies that a particular direction must be earliest
    in one subset. Condition on the first element of the remaining union.
    If it is not the required answer for every set containing it, discard
    this branch. Otherwise remove those conditions and recurse.
    """
    @lru_cache(None)
    def count(remaining):
        if not remaining:
            return Fraction(1)
        union = set().union(*(group for first,group in remaining))
        possible = {first for first,group in remaining}
        for first,group in remaining:
            possible -= group-{first}
        return sum((count(tuple(row for row in remaining if row[0]!=first))
                    for first in possible), Fraction())/len(union)
    result = count(tuple(minima))
    count.cache_clear()
    return result


def enumerate_paths(player,ds):
    out = []
    def visit(prefix):
        record,conditions = [],[]
        def oracle(w):
            failed = frozenset(i for i in ds if dot(w,CODES[i])<=0)
            answer = None
            if failed:
                if len(record)==len(prefix):
                    raise Fork(sorted(failed))
                answer = prefix[len(record)]
                require(answer in failed,"unjustified counterexample")
                conditions.append((answer,failed))
            record.append([LABELS[w],answer])
            return None if answer is None else CODES[answer]
        try:
            solved = player(oracle)
        except Fork as branch:
            for d in branch.args[0]:
                require(d not in prefix,"repeated failure")
                visit((*prefix,d))
            return
        p = probability(conditions)
        require(solved and p>0 and len(record)==len(prefix)+1,"incomplete terminal path")
        out.append([record,p.numerator,p.denominator])
    visit(())
    require(sum(Fraction(a,b) for _,a,b in out)==1,"missing orders")
    return out


def summary(cases):
    rows = {}
    for tag in (*NAMES,*GAMES):
        total = cases0 = variable = best = worst = 0
        mean = Fraction()
        for subject in cases:
            paths = subject[tag]
            sizes = [len(p) for p,_,_ in paths]
            total += len(paths)
            variable += min(sizes)!=max(sizes)
            best += min(sizes)
            worst += max(sizes)
            mean += sum(len(p)*Fraction(a,b) for p,a,b in paths)
            cases0 += min(sizes)==1
        rows[tag] = [total,cases0,variable,best,worst,mean.numerator,mean.denominator]
    return rows


def study():
    header,*rows = map(json.loads,(ROOT/"attempt.jsonl").read_bytes().splitlines())
    require(tuple(header["policies"])==POLICIES and len(rows)==128,"roster")
    resources = prepare()
    game = {name:controller(name[5:]) for name in GAMES}
    def try_programs(tag,verifier):
        if tag in game:
            return game[tag].search(verifier).solved
        return run(tag,verifier,resources)[1]=="solved"
    submitted = {}
    for method in GAMES:
        trials = []
        for row in rows:
            def oracle(w):
                return next((CODES[i] for i in row["feedback"] if dot(CODES[i],w)<=0),None)
            outcome = game[method].search(oracle)
            require(outcome.solved==bool(row["solutions"]),"wrong decision")
            trials.append([[LABELS[w],None if d is None else CODES.index(d)] for w,d in outcome.history])
        submitted[method] = trials
    cases = []
    for i,row in primary(rows):
        item = {"id":i}
        for tag in (*NAMES,*GAMES):
            paths = enumerate_paths(lambda f:try_programs(tag,f),row["feedback"])
            expected = submitted[tag][i-1] if tag in GAMES else row["runs"][POLICIES.index(tag)][1]
            require(any(path==expected for path,_,_ in paths),"registered path lost")
            item[tag] = paths
        cases.append(item)
    require(len(cases)==42,"changed cohort")
    for tag,trials in submitted.items():
        print(tag,"fixed order, primary",sum(len(trials[v["id"]-1]) for v in cases),
              "all",sum(map(len,trials)),dict(sorted(Counter(map(len,trials)).items())))
    report = summary(cases)
    print("Paths, first tries, variable costs, best, worst, expectation numerator and denominator")
    for name,record in report.items():
        print(name,*record)
    return dict(replay=submitted,primary=cases,totals=report)


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--record",action="store_true")
    args = p.parse_args()
    if args.record:
        require(not OUTPUT.exists(),"existing analysis")
    raw = pack(study())
    if args.record:
        with OUTPUT.open("xb") as out:
            out.write(zlib.compress(raw,9))
    require(zlib.decompress(OUTPUT.read_bytes())==raw,"different trajectories")
    print(OUTPUT,len(raw),OUTPUT.stat().st_size,sha256(raw).hexdigest())
