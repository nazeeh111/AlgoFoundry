"""Policies see a budget and an oracle returning at most one failed comparison."""
from random import Random

from algofoundry.quiet_rank import (PROGRAMS, COUNT, ALL, Ranking, weights, agrees,
                                    distance, valid, first, minimax)
from algofoundry.routed import require
from bench.quiet_fit import source

LIMIT = 8
POLICIES = ("initial","after2","after3","after4","frequency","last","scrambled",
            "local","alternating","random","blind","minimax","minimax_vote","memory","informed")


def private_programs():
    """Every panel instrument has a private symbol for each nonempty mask."""
    pairs = [(a,b) for a in range(1,4) for b in range(1,5-a)]
    return valid([tuple(int(i==2*a-2)-int(i==2*b-1) for i in range(6)) for a,b in pairs])


def prepare():
    learned = weights()
    last = [x-y for x,y in zip(learned["4"],learned["3"],strict=True)]
    raw_index = {w:i for i,w in enumerate(PROGRAMS)}
    scrambled = [learned["4"][raw_index[w[1:]+w[:1]]] for w in PROGRAMS]
    mixed = list(range(COUNT))
    Random(192831).shuffle(mixed)
    priorities = {f"after{k}":learned[str(k)] for k in range(2,5)}
    priorities.update(initial=[0]*COUNT, frequency=learned["frequency"], last=last,
                      scrambled=scrambled,local=distance((2,-1,1,0,0,0)),
                      alternating=distance((1,-1,1,-1,1,-1)),random=mixed)
    ranks = {k:Ranking(v) for k,v in priorities.items()}
    corpus = {d for _,block in source() for _,d in block}
    memory = []
    for d in sorted(corpus):
        solved = valid(d)
        if solved:
            memory.append((frozenset(d),solved))
    return ranks,memory


def storage(resources):
    """Logical table sizes in a fixed packed representation. No host addresses."""
    ranks,source_sets = resources
    byte_width = (COUNT+7)//8
    static = {}
    for method in POLICIES:
        name = {"minimax":"initial","informed":"initial","blind":"after4",
                "minimax_vote":"frequency","memory":"frequency"}.get(method,method)
        size = byte_width*len(ranks[name].buckets)
        if method=="memory":
            size += sum(byte_width+2+2*len(ds) for ds,_ in source_sets)
        static[method] = size
    return dict(actions=6*COUNT,ternary_masks=729*byte_width,
                survivor_mask=byte_width,policy_tables=static)


def recall(memory,observed,remaining,backup):
    """Retrieve the closest source problem with a surviving solution."""
    match = None
    for directions,labels in memory:
        live = labels & remaining
        if live:
            shared = len(observed & directions)
            if shared:
                # Prefer more matches, then a more restrictive example.
                key = (-shared,labels.bit_count(),first(live))
                if match is None or key<match:
                    match = key
    return match[-1] if match else backup.choose(remaining)


def run(policy,verify,resources,limit=LIMIT):
    require(policy in POLICIES,"unknown controller")
    rankings,memory = resources
    remaining = private_programs() if policy=="informed" else ALL
    observed = set()
    path = []
    for _ in range(limit):
        if policy=="blind":
            j = rankings["after4"].choose(remaining)
        elif policy in ("minimax","minimax_vote","informed"):
            prior = rankings["frequency" if policy=="minimax_vote" else "initial"]
            j = minimax(remaining,prior)
        elif policy=="memory":
            j = recall(memory,observed,remaining,rankings["frequency"])
        else:
            j = rankings[policy].choose(remaining)
        feedback = verify(PROGRAMS[j])
        path.append((j,feedback))
        if feedback is None:
            return path,"solved"
        if policy=="blind":
            remaining ^= 1<<j
        else:
            observed.add(feedback)
            remaining &= agrees(feedback)
            if not remaining:
                return path,"refuted"
    return path,"limit"
