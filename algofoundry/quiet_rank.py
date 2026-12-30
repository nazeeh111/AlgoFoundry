"""A learned prior for finding a stronger instrument-specific score.

Programs test marked and nuisance incidences at cardinalities one to three.
The training objective values a success by the additional experiments that
a miss would cost under completion in random order without replacement.
"""
from functools import lru_cache
from hashlib import sha256
from itertools import product
from math import gcd
from pathlib import Path
import json
import zlib

from algofoundry.routed import require


def simplicity(v):
    # Short integers first. At a tie prefer the expected sign of each term.
    return sum(map(abs,v)),tuple(-x if i%2==0 else x for i,x in enumerate(v))


PROGRAMS = tuple(sorted((v for v in product(range(-2,3),repeat=6) if gcd(*v)==1),
                        key=simplicity))
COUNT = len(PROGRAMS)
ALL = (1<<COUNT)-1
SCALE = 256
EXPECTED = "3f68790b9a6aaaa8496567a56a86c2e8098fa14cddfc767b26f238ff1984a818"


def dot(x,y):
    a,b,c,d,e,f = x
    return a*y[0]+b*y[1]+c*y[2]+d*y[3]+e*y[4]+f*y[5]


def first(mask):
    return (mask&-mask).bit_length()-1


@lru_cache(None)
def agrees(change):
    """One bit per program. A candidate survives only a strict preference."""
    bits = bytearray((COUNT+7)//8)
    for j,v in enumerate(PROGRAMS):
        if dot(change,v)>0:
            bits[j//8] |= 1<<(j%8)
    return int.from_bytes(bits,"little")


def valid(changes):
    bits = ALL
    for change in changes:
        bits &= agrees(change)
        if not bits:
            break
    return bits


def as_rule(program):
    from algofoundry.routed_quiet import Rule
    return Rule(tuple((i//2+1,1-i%2,c) for i,c in enumerate(program) if c),2)


class Ranking:
    def __init__(self,scores):
        require(len(scores)==COUNT,"wrong weight count")
        # Equal-score buckets make later counterexample filtering cheap.
        table = {}
        for i,w in enumerate(scores):
            table[w] = table.get(w,0) | (1<<i)
        self.buckets = tuple(table[w] for w in sorted(table,reverse=True))

    def choose(self,remaining):
        for mask in self.buckets:
            if options := mask & remaining:
                return first(options)
        raise ValueError("no legal program")

    def synthesize(self,verify,limit=8):
        """Ask for one failed constraint at a time. Return None on exhaustion.

        The verifier returns None only for a rule that covers all relevant
        pairs. It must otherwise return a six-entry ternary difference.
        """
        require(type(limit) is int and limit>=0,"invalid trial budget")
        remaining = ALL
        attempts = []
        for _ in range(limit):
            if not remaining:
                break
            program = PROGRAMS[self.choose(remaining)]
            feedback = verify(program)
            if feedback is None:
                attempts.append((program,None))
                return as_rule(program), attempts
            d = tuple(feedback)
            require(len(d)==6 and all(type(i) is int and -1<=i<=1 for i in d)
                    and dot(d,program)<=0,"invalid counterexample")
            attempts.append((program,d))
            remaining &= agrees(d)
        return None, attempts


def weights(path="model/quiet-rank.zlib"):
    dec = zlib.decompressobj()
    data = dec.decompress(Path(path).read_bytes(),300000)
    require(dec.eof and not dec.unconsumed_tail and not dec.unused_data
            and sha256(data).hexdigest()==EXPECTED, "unexpected program weights")
    return json.loads(data)


def load(stage="4",path="model/quiet-rank.zlib"):
    scores = weights(path)
    require(stage in scores,"unavailable stage")
    return Ranking(scores[stage])


def minimax(remaining,prior):
    """Find a program minimizing the largest set left by any ternary reply.

    A large reply class must be passed to avoid that worst case. Intersect
    all the largest classes together until the next group would empty the
    remaining choices. The previous intersection is precisely the set of
    one-step minimizers. This uses no target constraints.
    """
    counts = {}
    for d in product((-1,0,1),repeat=6):
        accepted = remaining & agrees(d)
        k = accepted.bit_count()
        counts[k] = counts.get(k,remaining) & accepted
    choices = remaining
    for k in sorted(counts,reverse=True):
        if not (choices & counts[k]):
            return prior.choose(choices)
        choices &= counts[k]
    raise ArithmeticError("zero direction absent")


def distance(program):
    return [-sum(abs(x-y) for x,y in zip(v,program,strict=True)) for v in PROGRAMS]
