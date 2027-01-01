"""Find sparse edits to a program-label acquisition policy. No target inputs."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from time import process_time
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.quiet_acquire import CAP, PATH, system, bits
from algofoundry.routed import require
from bench.routed_train import pack


def compile_policy(cap=CAP):
    game = system()
    choices = {}

    @lru_cache(65536)
    def rank(t, u):
        """Gaussian elimination on the restricted failure matrix over F2."""
        pivots = {}
        for j in bits(t):
            v = u & game.failures[j]
            while v:
                z = v.bit_length()
                if z not in pivots:
                    pivots[z] = v
                    break
                v ^= pivots[z]
        return len(pivots)

    @lru_cache(16384)
    def reduced(t, u):
        return game.normalize(t, u)[:2]

    def children(t, u, i):
        yield reduced(t, u & game.possible[i])
        for target in game.negative(t, u, i):
            yield reduced(target, u)

    @lru_cache(62000)
    def can(t, u, b):
        if t.bit_count() <= b or rank(t, u) <= b:
            return True
        if not b:
            return False
        ranked = game.priority(t, u)
        for k, (risk, _, i) in enumerate(ranked[:5]):
            if risk > ranked[0][0]+2:
                break
            if all(can(v, w, b-1) for v, w in children(t, u, i)):
                choices[t, u, b] = i, k
                return True
        return False

    start = (*reduced(game.all_rows, game.all_replies), cap)
    require(can(*start), "no plan in the candidate shortlist")
    seen, corrections = set(), []

    def visit(t, u, b):
        key = t, u, b
        if key in seen or key not in choices:
            return
        seen.add(key)
        i, k = choices[key]
        if k:
            corrections.append([format(t, "x"), format(u, "x"), b, i])
        for v, w in children(t, u, i):
            visit(v, w, b-1)

    visit(*start)
    info = dict(root_rank=rank(*start[:2]), reachable=len(seen), edits=len(corrections),
                levels=sorted(Counter(v[2] for v in corrections).items()))
    rank.cache_clear()
    reduced.cache_clear()
    can.cache_clear()
    return pack(sorted(corrections)), info


if __name__ == "__main__":
    start = process_time()
    raw, stats = compile_policy()
    require(zlib.decompress(PATH.read_bytes()) == raw, "changed acquisition plan")
    print("Offline search", stats, "process seconds", round(process_time()-start, 3))
    print(len(raw), "bytes", sha256(raw).hexdigest())
