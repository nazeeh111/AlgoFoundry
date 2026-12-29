"""Exact marked-event recovery with arbitrarily many additive nuisance events.

An event chooses one channel and one allowed integer amplitude. All choices
are independent. A channel reports its sum, optionally reduced modulo m.
The first event is marked. Only its channel is required.

The general compiler handles arbitrary finite amplitude sets. The smaller
one handles one magnitude per event with independent signs, including even m.
None means two distinct correct answers can produce the same observation.
"""
from collections.abc import Sequence
from dataclasses import dataclass

from algofoundry.routed import require


def ring(modulus):
    require(modulus is None or type(modulus) is int and modulus >= 2, "invalid modulus")


def residue(x, modulus):
    return x if modulus is None else x % modulus


def observation(signals, modulus):
    row = signals if isinstance(signals, Sequence) else tuple(signals)
    require(len(row) >= 2 and all(type(v) is int for v in row), "need two or more integer channels")
    return row, residue(sum(row), modulus)


def unique(indices):
    winner = next(indices, None)
    require(winner is not None and next(indices, None) is None, "expected one marked channel")
    return winner


@dataclass(frozen=True)
class Folded:
    modulus: int | None
    pairs: frozenset

    def select(self, signals):
        """Use on legal observations. Invalid arrays need not be detected."""
        m = self.modulus
        row, total = observation(signals, m)
        return unique(i for i, x in enumerate(row)
                      if (residue(x, m), residue(total-x, m)) in self.pairs)


def folded(alphabets, modulus=None):
    """Compile all possible pairs of the marked reading and the sum of the rest."""
    ring(modulus)
    pairs = None
    for choices in alphabets:
        event = set()
        for x in choices:
            require(type(x) is int, "expected integer amplitudes")
            event.add(residue(x, modulus))
        require(event, "empty amplitude set")
        if pairs is None:
            pairs = {(x, 0) for x in event}
            continue
        pairs = {pair for x, y in pairs for v in event for pair in
                 ((residue(x+v, modulus), y), (x, residue(y+v, modulus)))}
    require(pairs, "missing marked event")
    if any((y, x) in pairs for x, y in pairs):
        return None
    return Folded(modulus, frozenset(pairs))


def halves(value, modulus):
    """All group elements k with 2k = value. There can be two."""
    if modulus is None:
        return () if value % 2 else (value//2,)
    value %= modulus
    if modulus % 2:
        return ((value + (value % 2)*modulus)//2,)
    return () if value % 2 else (value//2, (value+modulus)//2)


@dataclass(frozen=True)
class Signed:
    modulus: int | None
    target: int
    total: int
    sums: frozenset

    def select(self, signals):
        """Two subset sums determine a folded observation, even for even periods."""
        m = self.modulus
        row, q = observation(signals, m)
        first = {k for h in (self.target, -self.target)
                 for k in halves(self.total+h-q, m) if k in self.sums}
        return unique(i for i, x in enumerate(row)
                      if any(residue(k+q-x, m) in self.sums for k in first))


def signed(magnitudes, modulus=None):
    """Compile signed amplitudes with one positive integer magnitude per event.

    The sum table contains at most m entries modulo m. With exact integers
    the number of different sums can grow exponentially in the event count.
    """
    ring(modulus)
    target = None
    total = 0
    sums = {0}
    for b in magnitudes:
        require(type(b) is int and b > 0, "expected positive magnitudes")
        b = residue(b, modulus)
        if target is None:
            target = b
            continue
        total = residue(total+b, modulus)
        sums |= {residue(x+b, modulus) for x in sums}
    require(target is not None, "missing marked event")

    def difference(value):
        return any(residue(x+value, modulus) in sums for x in sums)

    # Confusability can involve the nonzero element of order two.
    if any(difference(r) and difference(target-r) for r in halves(0, modulus)):
        return None
    return Signed(modulus, target, total, frozenset(sums))
