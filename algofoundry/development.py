"""Exploratory training and validation. No final test inputs or scores."""
import random

from .core import Task
from .matrix import Matrix
from .tasks import corpus


def phase(stage, n, seed):
    families = (["taps"], ["drop", "walk", "tiles"], ["taps", "drop", "walk", "tiles"])
    items = corpus(families[stage], n, seed)
    return [Matrix.masks(t) for t in items]


def development():
    dev = [Matrix.masks(t) for t in corpus(["jagged"], 80, 71)]
    for r in range(2, 7):
        dev.append(Matrix.masks(Task.create(f"disk-{r}", [[(x, y, 0)
            for x in range(-r,r+1) for y in range(-r,r+1) if x*x+y*y <= r*r]])))
    return dev
