"""Matched verifier budgets on registered instruments. Replay is read-only."""
from argparse import ArgumentParser
from itertools import product
from pathlib import Path
from time import process_time_ns
import json
import os
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools import quiet_lock as lock
from algofoundry.quiet_rank import PROGRAMS, agrees, dot, valid
from algofoundry.routed import require
from bench.quiet_agents import POLICIES, prepare, run, storage, LIMIT
from bench.quiet_targets import FAMILIES, directions, generate, roster, feedback_order
from bench.quiet_fit import source


def encode(d):
    number = 0
    for x in d:
        number = 3*number+x+1
    return number


def setup():
    start = process_time_ns()
    for d in product((-1,0,1),repeat=6):
        agrees(d)
    masks = process_time_ns()
    resources = prepare()
    return resources,[masks-start,process_time_ns()-masks]


def episode(book,ordered,resources,idx):
    """The policies receive no book, case key, seed or oracle state."""
    def verifier(program):
        failures = [d for d in ordered if dot(d,program)<=0]
        return failures[0] if failures else None
    solutions = valid(ordered)
    runs = {}
    elapsed = {}
    turn = idx % len(POLICIES)
    for policy in POLICIES[turn:]+POLICIES[:turn]:
        start = process_time_ns()
        path,status = run(policy,verifier,resources)
        elapsed[policy] = process_time_ns()-start
        require((status!="refuted" or not solutions) and
                (status!="solved" or solutions>>path[-1][0]&1), "invalid certificate")
        runs[policy] = [status,[[j,None if d is None else encode(d)] for j,d in path]]
    return dict(book=book,feedback=list(map(encode,ordered)),solutions=solutions.bit_count(),
                runs=[runs[k] for k in POLICIES],ns=[elapsed[k] for k in POLICIES])


def check_row(saved,actual):
    require(set(saved)==set(actual) and len(saved["ns"])==len(POLICIES) and
            all(type(t) is int and t>=0 for t in saved["ns"]),"row timing shape")
    require(lock.line(saved)==lock.line(dict(actual,ns=saved["ns"])),"observation difference")


def costs(row):
    return [len(v) if status=="solved" else LIMIT+1 for status,v in row["runs"]]


def aggregate(rows):
    training = {tuple(sorted(map(encode,ds))) for _,cases in source() for _,ds in cases}
    exposures = json.loads(lock.EXPOSED.read_bytes())
    require(training==set(map(tuple,exposures["training"])),"exposure inventory changed")
    blocked = {tuple(k) for section in exposures.values() for k in section}
    old = set().union(*blocked)
    seen = set()
    chosen = []
    novel = []
    unsat = []
    for row in rows:
        key = tuple(sorted(row["feedback"]))
        if key not in seen and key not in blocked:
            if row["solutions"]:
                chosen.append(row)
                if not old.issuperset(key):
                    novel.append(row)
            else:
                unsat.append(row)
        seen.add(key)
    cohorts = dict(primary=chosen,new_direction=novel,refutation=unsat,
                   all_feasible=[r for r in rows if r["solutions"]],all=rows)
    for family in FAMILIES:
        cohorts[family] = [r for r in chosen if r["book"]["key"][0]==family]
    stats = {}
    for name,cases in cohorts.items():
        matrix = {}
        for j,p in enumerate(POLICIES):
            loss = [costs(r)[j] for r in cases]
            trial = [r["runs"][j] for r in cases]
            matrix[p] = [loss.count(1),sum(s=="solved" for s,_ in trial),sum(loss),
                         sum(len(v) for _,v in trial),sum(s=="refuted" for s,_ in trial)]
        stats[name] = dict(n=len(cases),methods=matrix)
    main = stats["primary"]["methods"]
    total = {p:v[2] for p,v in main.items()}
    advances = total["initial"]>total["after2"]>total["after3"]>total["after4"]
    best = all(total["after4"]<v for k,v in total.items() if k!="after4")
    passed = bool(chosen) and advances and best and all(stats[key]["n"] for key in FAMILIES)
    primary = POLICIES.index("after4")
    divergence = {}
    for j,p in enumerate(POLICIES):
        changed = sum(r["runs"][primary][1]!=r["runs"][j][1] for r in chosen)
        saved = sum(costs(r)[primary]<costs(r)[j] for r in chosen)
        lost = sum(costs(r)[primary]>costs(r)[j] for r in chosen)
        divergence[p] = [changed,saved,lost]
    return dict(unique=len(seen),overlap=len(seen&training),exposed=len(seen&blocked),
                divergence=divergence,metrics=stats,progressive=advances,best=best,passed=passed)


def append(item):
    with lock.JOURNAL.open("ab") as out:
        out.write(lock.line(item))
        out.flush()
        os.fsync(out.fileno())


def execute(create=False,resume=False,measure=False):
    writing = create or resume
    if writing:
        seed,_ = lock.history(recording=True)
        expected = {lock.LIST,lock.EXPOSED,lock.REG} | ({lock.JOURNAL} if resume else set())
        require(set(lock.ROOT.iterdir())==expected,"prior attempt or unexpected artifact")
    else:
        seed = lock.offline()
    resources,preparation = setup()
    header = dict(seed=seed,policies=POLICIES,limit=LIMIT,subjects=len(roster()),
                  bytes=storage(resources),setup_ns=preparation)
    if create:
        with lock.JOURNAL.open("xb") as dest:
            dest.write(lock.line(header))
            dest.flush()
            os.fsync(dest.fileno())
    log = lock.JOURNAL.read_bytes()
    lines = log.splitlines(keepends=True)
    stored = [json.loads(b) for b in lines]
    require(stored and all(lock.line(item)==b for item,b in zip(stored,lines,strict=True)),
            "noncanonical journal")
    first = stored[0]
    require(len(first["setup_ns"])==2 and all(type(x) is int and x>0 for x in first["setup_ns"]) and
            lock.line(dict(header,setup_ns=first["setup_ns"]))==lines[0],"wrong protocol header")
    keys = roster()
    require(len(stored)<=len(keys)+1 and (writing or len(stored)==len(keys)+1),"journal length")
    rows = []
    for idx,key in enumerate(keys):
        book = generate(seed,key)
        order = feedback_order(seed,key,directions(book))
        actual = episode(book,order,resources,idx)
        if idx+1<len(stored):
            saved = stored[idx+1]
            check_row(saved,actual)
        else:
            require(writing,"unrecorded target")
            saved = actual
            append(saved)
        rows.append(actual if measure else saved)
    summary = aggregate(rows)
    output = lock.line(summary)
    if writing:
        with lock.SUMMARY.open("xb") as out:
            out.write(output)
    require(output==lock.SUMMARY.read_bytes(),"summary drift")
    if not measure:
        require(lock.JOURNAL.read_bytes()==b"".join(map(lock.line,[first,*rows])),"journal readback")
    print("Setup ns, masks and policies",preparation if measure else first["setup_ns"])
    print("Packed table bytes",header["bytes"])
    print("Unique / training overlap / all exposed",summary["unique"],summary["overlap"],summary["exposed"])
    for k,item in summary["metrics"].items():
        print(k,item["n"],"after4",item["methods"]["after4"])
    print("Policy, primary [first, solved, cost, submissions, refutations], all process ns")
    for j,p in enumerate(POLICIES):
        print(p,summary["metrics"]["primary"]["methods"][p],sum(r["ns"][j] for r in rows),
              "paths, savings, losses",summary["divergence"][p])
    print("Progressive / best / passes",summary["progressive"],summary["best"],summary["passed"])


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--record",action="store_true")
    mode.add_argument("--resume",action="store_true")
    mode.add_argument("--measure",action="store_true")
    args = parser.parse_args()
    execute(args.record,args.resume,args.measure)
