"""Sharpness of the four-lane obstruction for a 64-word monotone tile."""
from itertools import combinations


def need(test, detail):
    if not test:
        raise ArithmeticError(detail)


def example():
    # The global tilt t makes the sequence nondecreasing.
    v = [-((-max(3*t-34, 4*t-63))//64) for t in range(64)]
    v[0], v[12], v[33], v[48] = 1, 0, 3, 2
    return tuple(x+t for t, x in enumerate(v))


def audit():
    y = example()
    need(len(y) == 64 and all(a <= b for a, b in zip(y, y[1:])), "monotonicity")
    core = (0, 12, 33, 48)
    need([y[k] for k in core] == [1, 12, 36, 50], "wrong witness")

    def spread(ids, b, scale=1):
        values = [64*y[t]*scale-b*t for t in ids]
        return max(values)-min(values)

    # Check all 65,536 allowed integer slopes on just these four positions.
    best = min((spread(core, b), b) for b in range(-32768, 32768))
    need(best == (128, 68) and spread(range(64), 68) == 128, "integer threshold")
    # Real slope 67.5 has smaller spread. The units are scaled by two.
    relaxed = spread(range(64), 135, 2)
    need(relaxed <= 254, "relaxation must pass")
    witnesses = {}
    for k in core:
        chosen = [t for t in range(64) if t != k]
        b = 67 if k in (12, 33) else 68
        margin = spread(chosen, b)
        need(margin <= 127, ("deletion", k, margin))
        witnesses[k] = [b, margin]
    count = 0
    for triple in combinations(range(64), 3):
        need(min(spread(triple, 67), spread(triple, 68)) <= 127, "shorter obstruction")
        count += 1
    need(count == 41664, "triple count")
    return dict(length=len(y), core=core, triples=count, deletion=witnesses,
                best=best, doubled_real_spread=relaxed)


if __name__ == "__main__":
    print(audit())
