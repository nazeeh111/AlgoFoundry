"""Discovery experience and development data. No evaluation generators here."""
import random
from .core import Task


def draw(rng, kind):
    ri = rng.randint
    if kind == "drop":
        w, h = ri(4, 8), ri(3, 7)
        p = rng.uniform(.42, .93)
        return [[(x, y, 0) for y in range(h) for x in range(w) if rng.random() < p]]
    if kind == "walk":
        points = {(0, 0, 0)}
        n = ri(12, 36)
        while len(points) < n:
            x, y, _ = rng.choice(sorted(points))
            dx, dy = rng.choice([(1, 0), (0, 1), (-1, 0), (0, -1)])
            points.add((x + dx, y + dy, 0))
        return [points]
    if kind == "taps":
        return [[(x, 0, 0) for x in rng.sample(range(ri(24, 52)), ri(8, 22))]
                for _ in range(ri(1, 3))]
    if kind == "tiles":
        rows = []
        parts = [rng.sample([(x, y, 0) for x in range(4) for y in range(4)], ri(3, 7))
                 for _ in range(3)]
        for _ in range(ri(1, 3)):
            row = set()
            for _ in range(ri(2, 4)):
                a, b = ri(-5, 5), ri(-4, 4)
                row.update((x + a, y + b, 0) for x, y, _ in rng.choice(parts))
            rows.append(row)
        return rows
    if kind == "jagged":
        return [[(i, j, 0) for i in range(ri(4, 9))
                 for j in range(-ri(0, 3), ri(1, 5))]]
    raise ValueError(kind)


def corpus(kinds, n, seed, exclude=()):
    rng = random.Random(seed)
    seen = {t.canonical() for t in exclude}
    tasks = []
    while len(tasks) < n:
        i = len(tasks)
        kind = kinds[i % len(kinds)]
        masks = draw(rng, kind)
        if min(map(len, masks)) < 5:
            continue
        task = Task.create(f"{kind}-{seed}-{i}", masks)
        key = task.canonical()
        if key not in seen:
            tasks.append(task)
            seen.add(key)
    return tasks
