"""Synthesize four-event instruments that force a long search.

The first two proposals of every uniform greedy policy are forced along
the prefix (280, 579). Construct a five-rejection adversary after that
prefix even if the policy is allowed to choose absolutely any continuation.
A separate checker needs only the resulting books and finite proof.
"""
from collections import defaultdict
from functools import lru_cache
from itertools import product
from pathlib import Path
import json
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.quiet_balance import bits
from algofoundry.routed import require
from bench.quiet_game import CODES, diff, game, maximal, passes, private
from bench.quiet_witnesses import common, observations
from bench.routed_train import pack

PROOF = Path("results/routed/balance-proof.zlib")
FACE = Path("results/routed/balance-face.json")
PREFIX = (280, 579)


def alphabet():
    """Try at most one cause per flag. Exhaustiveness is not needed."""
    choices = [[0] + [m for m in range(1, 16) if m.bit_count() == size and m % 2 == mark]
               for size in (1, 2, 3) for mark in (1, 0)]
    for row in product(*choices):
        group = tuple(sorted(m for m in row if m))
        if len(group) >= 2 and not any(a & 1 and not a & b for a in group for b in group):
            yield group, tuple(int(bool(m)) for m in row)


def compete(x, y):
    return any(a & 1 and not a & b for a in x for b in y)


@lru_cache(None)
def graph(j):
    """Compatible shared symbols are adjacent. Index the edges by what they force."""
    vertices = [(g, x) for g, x in alphabet() if private(x) >> j & 1]
    neighbors = [1 << i for i in range(len(vertices))]
    causes = defaultdict(set)
    local = []
    for i, (g, _) in enumerate(vertices):
        local.append(observations([g]))
        for d in local[-1]:
            causes[d].add(1 << i)
    for i, (g, x) in enumerate(vertices):
        for k in range(i):
            h, y = vertices[k]
            tests = []
            if compete(g, h):
                tests.append(diff(x, y))
            if compete(h, g):
                tests.append(diff(y, x))
            if common(tests) >> j & 1:
                neighbors[i] |= 1 << k
                neighbors[k] |= 1 << i
                for d in tests:
                    if d not in local[i] and d not in local[k]:
                        causes[d].add((1 << i) | (1 << k))
    return [g for g, _ in vertices], neighbors, causes


def realize(path, player):
    """Find a clique with a witness to every specified comparison."""
    groups, adjacent, ways = graph(player)
    requested = [CODES[z] for z in path]
    if not all(d in ways for d in requested):
        return None

    @lru_cache(None)
    def select(todo, available):
        if not todo:
            return 0
        options = []
        for d in todo:
            here = [s for s in ways[d] if s & available == s]
            if not here:
                return None
            options.append((len(here), d, here))
        for trial in sorted(min(options)[2], key=lambda x: (x.bit_count(), x)):
            compatible = available
            for j in bits(trial):
                compatible &= adjacent[j]
            missing = tuple(d for d in todo if not any(x & trial == x for x in ways[d]))
            more = select(missing, compatible)
            if more is not None:
                return more | trial
        return None

    result = select(tuple(sorted(requested)), (1 << len(groups)) - 1)
    select.cache_clear()
    if result is None:
        return None
    book = tuple(groups[j] for j in bits(result))
    tests = observations(book)
    require(set(requested) <= tests and common(tests) >> player & 1, "missing witness")
    return book


def construct():
    catalog = maximal()
    _, options = game([ds for j, ds in catalog])
    root = (1 << len(catalog)) - 1
    masks = {z: sum(1 << i for i, (_, ds) in enumerate(catalog) if d in ds)
             for z, d in enumerate(CODES)}
    old = json.loads(zlib.decompress(Path("results/routed/game-witnesses.zlib").read_bytes()))
    books = [tuple(map(tuple, row)) for row in old["books"] + old["extra"]]
    requirements = [observations(g) for g in books]
    support = {z: sum(1 << i for i, ds in enumerate(requirements) if d in ds)
               for z, d in enumerate(CODES) if masks[z]}

    def witness(path):
        state = root
        for z in path:
            state &= masks[z]
        for i in bits(state):
            book = realize(path, catalog[i][0])
            if book is not None:
                return book
        return None

    @lru_cache(None)
    def force(path):
        """Construct a rejection cover for every consistent next proposal."""
        state = root
        old_mask = (1 << len(books)) - 1
        for z in path:
            state &= masks[z]
            old_mask &= support[z]
        k = 7 - len(path)
        if not k:
            leaf = books[next(bits(old_mask))] if old_mask else witness(path)
            return ("book", leaf) if leaf is not None else None
        live = common(CODES[z] for z in path)
        branches = []
        choices = [(state & masks[z], passes(CODES[z]), z, (old_mask & s).bit_count())
                   for z, s in support.items() if state & masks[z] and live & ~passes(CODES[z])
                   and not options(state & masks[z], k-1)]
        while live:
            available = [c for c in choices if live & ~c[1]]
            if not available:
                return None
            item = max(available, key=lambda c: (
                c[0] != state, (live & ~c[1]).bit_count(), c[3], c[0].bit_count(), -c[2]))
            choices.remove(item)
            _, yes, z, _ = item
            child = force(tuple(sorted((*path, z))))
            if child is not None:
                branches.append((z, child))
                live &= yes
        for entry in branches[::-1]:
            rest = [d for d, _ in branches if d != entry[0]]
            if not common(CODES[z] for z in (*path, *rest)):
                branches.remove(entry)
        return "split", tuple(branches)

    tree = force(PREFIX)
    require(tree is not None, "greedy obstruction missing")
    # Share identical subproofs, with nonnegative node IDs and negative leaf IDs.
    leaves, nodes = {}, {}

    def visit(t):
        label, payload = t
        if label == "book":
            return leaves.setdefault(payload, -1-len(leaves))
        children = tuple((z, visit(x)) for z, x in payload)
        return nodes.setdefault(children, len(nodes))

    index = visit(tree)
    # The first order defeats one exceptional donor. The other two orders
    # separate a pair of optimal distributions from every strict mixture.
    examples = {}
    for key, path in (
        ("excluded", (401, 316, 388, 247, 365, 259, 246)),
        ("left", (401, 316, 388, 247, 246, 279, 258)),
        ("right", (401, 316, 388, 247, 246, 279, 351)),
    ):
        book = witness(tuple(sorted(path)))
        require(book is not None, "missing sensitivity example")
        examples[key] = dict(leading=path, groups=book)

    print("Books", len(leaves), "internal nodes", len(nodes), "examples", len(examples))
    options.cache_clear()
    force.cache_clear()
    graph.cache_clear()
    return dict(prefix=PREFIX, nodes=list(nodes), root=index, books=list(leaves), examples=examples)


def construct_face():
    """One real instrument per possible last program in the four-way branch."""
    catalog = maximal()
    ids = (10, 28, 32, 53)
    leading = (401, 316, 388, 247)
    drops = {}
    for i in ids:
        player = catalog[i][0]
        drops[i] = [k for k, d in enumerate(CODES) if not (passes(d) >> player) & 1
                    and all((d in catalog[j][1]) == (i != j) for j in ids)]
    rows = []
    for target in ids:
        for replies in product(*(drops[i] for i in ids if i != target)):
            path = tuple(sorted((*leading, *replies)))
            found = realize(path, catalog[target][0])
            if found is not None:
                rows.append(dict(winner=target, replies=replies, groups=found))
                break
        else:
            raise ArithmeticError("no four-way witness")
    graph.cache_clear()
    return rows


if __name__ == "__main__":
    require(pack(construct()) == zlib.decompress(PROOF.read_bytes()), "different lower proof")
    require(pack(construct_face()) == FACE.read_bytes(), "different boundary witnesses")
    print("Reconstructed the lower proof, three sensitivity examples and four boundary witnesses")
