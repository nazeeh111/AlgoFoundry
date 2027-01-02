"""Frozen controls, budgets and decision rule for the six activation tables."""
from collections import Counter
from hashlib import sha256
from random import Random
from time import process_time_ns
import json
import zlib

from algofoundry.gatecodec import (ZERO, atom, atoms, canonical, compile_image, ensure,
                                  fit, locations, ramp, sections, shape)
from algofoundry.gatesearch import REGULAR, TileSearch, refine
from bench.gate_controls import ANSWERS, CONTROL, EXPOSED, optimal_set
from bench.gate_fit import MODEL
from bench.gate_risk import RANK
from bench.gate_sources import fingerprint
from verification.gate_four import example
from verification.gate_game import challenge

STATES = ("plain", "fixed", "elementary", "components")
OTHERS = ("single", "recent", "separated", "random", "local")
PROCEDURES = (*STATES, *OTHERS, "line", "boost", "blind", "static", "chord")
BUDGETS = (1, 2, 3, 4, 32)
RULE = "components"
PRIMARY = 3
WORK = (352, 512, 768, 1024, 1536, 2048)


def libraries():
    m = {k: tuple(map(tuple, v)) for k, v in json.loads(MODEL.read_bytes()).items()}
    m["single"] = m["components_single"]
    m["recent"] = tuple(map(tuple, json.loads(CONTROL.read_bytes())["library"]))
    v = m[RULE][1:]
    reverse = v[::-1]
    for i in range(len(v)):
        reassigned = (ZERO,)+tuple((a[0], b[1]) for a, b in zip(
            v, reverse[i:]+reverse[:i], strict=True))
        if len({canonical(shape(q)) for q in reassigned}) == 32:
            m["separated"] = reassigned
            break
    sample = sorted(set(atoms())-{0}, key=lambda k: sha256(f"fixed-grid/{k}".encode()).digest())
    m["random"] = (ZERO,)+tuple((0, a) for a in sample[:31])
    m["line"] = (ZERO,)
    for name in STATES+OTHERS[:-1]:
        ensure(len(m[name]) == 32 and m[name][0] == ZERO, "bad expression count")
        ensure(len({canonical(shape(q)) for q in m[name]}) == 32, "collapsed control")
    return m


def custom(y):
    """Local agent. Estimate curvature and kink size directly from nine readings.

    Compare the sampled deviations from the chord to those of each unit
    shape and try neighboring integer coefficients. It can use a different
    library on every tile. Its per-tile parameter cost is waived in the
    width comparison.
    """
    def centered(values):
        x, z = values[0], values[-1]-values[0]
        return tuple(63*(v-x)-i*z for i, v in zip(REGULAR, values, strict=True))

    target = centered([64*y[i] for i in REGULAR])
    amplitudes = []
    for k in (0, 1, 3, 5, 7, 9, 11, 13, 15):
        if k == 0:
            f, scale = [i*(63-i) for i in REGULAR], 128
        elif k == 1:
            f, scale = [i*(63-i)*(2*i-63) for i in REGULAR], 4096
        else:
            f, scale = [max(0, i-4*(k-1)) for i in REGULAR], 1
        delta = centered(f)
        dot = sum(a*b for a, b in zip(target, delta, strict=True))
        div = sum(a*a for a in delta)
        estimate = (2*scale*dot+div)//(2*div)
        if k > 1 and abs(estimate) > 256:
            estimate = (1 if estimate > 0 else -1)*(256+(abs(estimate)-248)//16)
        amplitudes.append((k, min(1023, max(-1023, estimate))))
    menu = [ZERO]
    for change in (0, -1, 1, -2, 2, -4, 4, -8, 8):
        for k, center in amplitudes:
            v = center+change
            if not v or abs(v) > 1023:
                continue
            if k > 1 and abs(v) > 256:
                v = (1 if v > 0 else -1)*(256+16*(abs(v)-256))
            pair = (0, atom(k, v))
            if pair not in menu:
                menu.append(pair)
                if len(menu) == 32:
                    return tuple(menu)
    raise ArithmeticError("short local menu")


def fixtures():
    """Additional development blocks used for unit and native integration tests."""
    for seed,n in [(71,1),(72,5),(188,992)]:
        rng=Random(seed)
        for _ in range(n):
            yield tuple(rng.randrange(65536) for i in range(64))
    yield (0,65535)*32
    yield tuple(41+3*i+i*i//9 for i in range(64))
    yield tuple((x+11)**2//31 for x in range(64))
    for g in range(0,64,7):
        yield tuple(300+i+round((i-g)**2/37) for i in range(64))
    for j in (0,64):
        yield tuple((i+j)**2//64 for i in range(64))


def exclusions():
    b = zlib.decompress(EXPOSED.read_bytes())
    ensure(len(b) == 4287*16, "development list")
    old = {b[i:i+16] for i in range(0, len(b), 16)}
    ensure(len(old) == 4287, "development duplicates")
    old.update(fingerprint(t)[:16] for t in fixtures())
    old.add(fingerprint(example())[:16])
    old.update(fingerprint(challenge(i, s))[:16] for i in range(1, 63) for s in (-1, 1))
    return old


def blind(y, library):
    order = TileSearch(library, order="sample").rank(y)
    calls = []
    for j in order:
        ans = fit(y, shape(library[j]))
        calls.append([j, min(16, ans.width), 0, [list(p) for p in ans.pairs],
                      len(library)*len(REGULAR)+64*(len(calls)+1)])
    return calls


def solve(tag, y, choices, weights):
    if tag == "blind":
        return None, blind(y, choices), len(choices)*len(REGULAR)
    if tag in ("boost", "chord", "static"):
        rule = {"boost": "tree", "chord": "chord", "static": "sample"}[tag]
        result, calls = TileSearch(choices, order=rule, weights=weights).search(y)
        return result, calls, len(choices)*len(REGULAR)
    return refine(y, choices)


def budget(calls):
    return [min(step[1] for step in calls[:k]) for k in BUDGETS]


def compile_table(key, truth, m, risk, timings):
    """Measure every first response. No trial on another tile updates the weights."""
    fraction, name = key
    spans = sections(truth, fraction)
    positions = locations(spans)
    plan, records = {}, []
    for i, pos in enumerate(positions):
        y = tuple(truth[pos:pos+64])
        shift = i % len(PROCEDURES)
        choices = {}
        costs = {}
        for tag in (*PROCEDURES[shift:], *PROCEDURES[:shift]):
            start = process_time_ns()
            lib = custom(y) if tag == "local" else m.get(tag, m[RULE])
            ans, runs, work = solve(tag, y, lib, risk)
            timings[tag] += process_time_ns()-start
            if tag == RULE:
                plan[pos] = ans
            choices[tag] = [runs, work]
            costs[tag] = min(r[1] for r in runs)
        ensure(all(costs[tag] == costs[RULE] for tag in ("static", "boost", "blind", "chord")),
               "same-library optimal width changed")
        records.append([pos, fingerprint(y)[:16].hex(), bool(ramp(y)), [choices[t] for t in PROCEDURES]])
    image = compile_image(truth, fraction, m[RULE], plan)
    decoded = [image.evaluate(i, m[RULE]) for i in range(65536)]
    ensure(decoded == truth, ("bitwise disagreement", key))
    return image, records


def run_panel(tables):
    m = libraries()
    risk = tuple(json.loads(RANK.read_bytes())[RULE])
    timings = Counter()
    packed, ledger = {}, {}
    for key, y in tables.items():
        compiled, row = compile_table(key, y, m, risk, timings)
        tag = key[1]+str(key[0])
        packed[tag] = compiled
        ledger[tag] = row
    return packed, ledger, dict(timings)


def score(ledger):
    old = exclusions()
    seen = set()
    selection, complete, first = [], [], []
    old_answers = set(json.loads(ANSWERS.read_bytes()))
    novel, stricter = [], []
    groups = {f: [] for f in ledger}
    for f, records in ledger.items():
        for pos, digest, affine, transcript in records:
            complete.append(transcript)
            sig = bytes.fromhex(digest)
            if not affine and sig not in old and sig not in seen:
                first.append([f, pos])
                selection.append(transcript)
                groups[f].append(transcript)
                # An exhaustive audit on the final library, after inference.
                blind_calls = transcript[PROCEDURES.index("blind")][0]
                codes = [v[1] for v in sorted(blind_calls)]
                ensure(len(codes) == 32, "incomplete answer set")
                support = optimal_set(codes)
                if support not in old_answers:
                    novel.append(transcript)
                    stricter.append([f, pos, support])
                    old_answers.add(support)
            seen.add(sig)

    def measure(rows):
        out = {}
        for i, tag in enumerate(PROCEDURES):
            use = [r[i] for r in rows]
            totals = [budget(calls) for calls, work in use]
            out[tag] = dict(width=[sum(b[j] for b in totals) for j in range(len(BUDGETS))],
                            limits=[sum(min(r[1] for r in trial if r[4] <= cap)
                                        for trial, _ in use) for cap in WORK],
                            fits=sum(len(v) for v, _ in use),
                            four=sum(min(4, len(v)) for v, _ in use),
                            work=sum(w for _, w in use), worst=max((len(v) for v, _ in use), default=0),
                            one=sum(b[0] == b[-1] for b in totals))
        return out

    cohort = measure(selection)
    parts = {k: measure(v) for k, v in groups.items()}
    all_rows = measure(complete)
    totals = {t: v["width"] for t, v in cohort.items()}

    def progressive(j):
        z = [totals[t][j] for t in STATES]
        return all(a > b for a, b in zip(z, z[1:]))

    def shift(f):
        v = parts[f]
        return v[RULE]["width"][PRIMARY] <= v["plain"]["width"][PRIMARY]

    claims = dict(coverage=all(groups.values()),
                  four_progress=progressive(PRIMARY), exact_progress=progressive(-1),
                  fixed_work=all(cohort[RULE]["limits"][3] < cohort[t]["limits"][3]
                                 for t in STATES[:-1]),
                  controls=all(totals[RULE][PRIMARY] < totals[t][PRIMARY] for t in OTHERS),
                  shift=all(shift(f) for f in groups),
                  efficiency=totals[RULE][PRIMARY] < totals["plain"][-1])
    return dict(keys=list(ledger), positions=first, unique=len(seen), kept=len(selection),
                sizes={k: len(v) for k, v in groups.items()}, physical=len(complete),
                claims=claims, passed=all(claims.values()),
                primary=cohort, tables=parts, raw=all_rows,
                unseen_positions=stricter, unseen=measure(novel))
