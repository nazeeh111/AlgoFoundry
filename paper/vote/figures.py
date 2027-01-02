"""Render vector figures from the exact records. Run with Matplotlib from the project root."""
from collections import Counter
from fractions import Fraction
from pathlib import Path
import json
import os
import sys

os.environ["MPL_IGNORE_SYSTEM_FONTS"] = "1"
import matplotlib
matplotlib.use("pdf")
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle, Polygon

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
sys.path.insert(0, str(ROOT))
from verification.quiet_balance import DIGEST, PROOF, audit_proof, IDX, universe
from verification.quiet_game import DELTA, accepts, check, concrete, load, read, solutions
from verification.quiet_guard import move

INK, GRAY, GRID = "#162d3b", "#486273", "#c3d0d5"
GREEN, RUST, BLUE, LIGHT = "#006858", "#ac4123", "#285d91", "#e4eeef"
plt.rcParams.update({"pdf.fonttype": 42, "font.family": "DejaVu Sans", "font.size": 9,
    "text.color": INK, "axes.labelcolor": INK, "axes.titlecolor": INK,
    "axes.spines.right": False, "axes.spines.top": False, "axes.edgecolor": GRAY,
    "axes.linewidth": .65, "xtick.color": GRAY, "ytick.color": GRAY,
    "xtick.labelsize": 8, "ytick.labelsize": 8, "axes.axisbelow": True,
    "axes.titleweight": "bold", "axes.titlesize": 10, "axes.unicode_minus": True})


def report(name):
    return json.loads((ROOT/"results"/(name+".json")).read_bytes())


def save(fig, name):
    fig.savefig(BASE/(name+".pdf"), pad_inches=.065, bbox_inches="tight",
                metadata={"CreationDate": None, "ModDate": None, "Creator": "Matplotlib"})
    plt.close(fig)


def text(ax, x, y, label, size=9, tone=INK, align="center", bold=False):
    ax.text(x, y, label, color=tone, ha=align, va="center", fontsize=size,
            weight="bold" if bold else "normal")


def trade():
    row = report("routed/guard-use")["examples"][0]
    names = ["late", "learned", "guard_late"]
    labels = ["Late block", "Two blocks", "Guarded"]
    fig, ax = plt.subplots(figsize=(7.15, 1.58))
    ax.set(xlim=(-2.05, 5.6), ylim=(-.51, 2.94))
    ax.axis("off")
    text(ax, -1.99, 2.72, "Strategy", 9, align="left", bold=True)
    for i in range(6):
        text(ax, i, 2.72, f"Call {i+1}", 8, tone=GRAY)
    for y, name, label in zip([2, 1, 0], names, labels, strict=True):
        text(ax, -1.99, y, label, 9, align="left")
        for i, (j, d) in enumerate(row["runs"][name]):
            ax.add_patch(Rectangle((i-.454, y-.36), .908, .72, lw=0, fc=GREEN if d is None else LIGHT))
            text(ax, i, y, j, 8.9, "white" if d is None else INK, bold=d is None)
    save(fig, "trade")


def cut():
    _, _, masks = universe()
    s = masks[280]
    values = [[max(((s&m).bit_count()*2 + sign*int(bool(s&m & (1 << 16)))
                    - sign*int(bool(s&m & (1 << 26)))) for d, m in masks.items()
                   if not accepts(d) >> IDX[j] & 1) for j in (11312, 8444)] for sign in (0, 1)]
    check(values == [[24, 26], [25, 25]], "wrong risk")
    fig, axes = plt.subplots(1, 2, figsize=(6.8, 1.43), gridspec_kw={"wspace": .60})
    for i, (ax, title) in enumerate(zip(axes, ["A    Uniform votes", "B    One vote moved"], strict=True)):
        ax.set_title(title, loc="left", pad=10)
        ax.set(xlim=(0, 30), ylim=(-.51, 1.51))
        ax.set_yticks([1, 0], ["11312", "8444"])
        ax.set_xticks([0, 5, 10, 15, 20, 25])
        ax.tick_params(length=0)
        ax.spines["left"].set_visible(False)
        ax.grid(axis="x", color=GRID, lw=.5)
        for k, val in enumerate(values[i]):
            ax.barh(1-k, val, height=.46, color=GREEN if k == i else "#94afb9")
            text(ax, val+1.82, 1-k, val, 9, bold=k == i)
    save(fig, "cut")


def mixture():
    record = report("routed/balance")
    passed = {(a, b) for a, b, _ in record["optimal"]}
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.20, 2.03), gridspec_kw={"wspace": .31})
    ax.set_title("A    Whole-vote transfers", loc="left", pad=8)
    ax.set(xlim=(-.5, 6.5), ylim=(5.5, -.5), xlabel="Donor", ylabel="Recipient")
    ax.set_xticks(range(7), record["loss"])
    ax.set_yticks(range(6), record["gain"])
    ax.tick_params(length=0)
    ax.spines[:].set_visible(False)
    for x, b in enumerate(record["loss"]):
        for y, a in enumerate(record["gain"]):
            good = (a, b) in passed
            ax.add_patch(Rectangle((x-.47, y-.46), .94, .92, fc=GREEN if good else RUST, lw=0))
            text(ax, x, y, 7 if good else 8, 7.9, "white", bold=True)
    bx.set_title("B    Splitting the removal", loc="left", pad=8)
    bx.set(xlim=(-.14, 1.14), ylim=(-.22, 1.04))
    bx.axis("off")
    a, b, c, m = (0, 0), (.5, .87), (1, 0), (.75, .435)
    for region, tint in (([a, b, m], "#bfe2d8"), ([a, c, m], "#f2c7b7")):
        bx.add_patch(Polygon(region, closed=True, fc=tint, lw=0))
    bx.plot([0, .5, 1, 0], [0, .87, 0, 0], color=GRAY, lw=.8)
    bx.plot([0, m[0]], [0, m[1]], color=GREEN, lw=1.6)
    bx.plot([.5, 1], [.87, 0], color=GREEN, lw=3)
    for (x, y), label in zip([a, b, c], [10, 20, 28], strict=True):
        bx.plot(x, y, "o", ms=4.8, color=GREEN)
        text(bx, x, y+(.117 if y else -.126), label, 9, bold=True)
    text(bx, .432, .467, "7 calls", 8.5, GREEN, bold=True)
    text(bx, .641, .14, "8 calls", 8.5, RUST, bold=True)
    save(fig, "mixture")


def repair():
    proof = read()[1]
    choices = [14512, 8444, 11312, 11313, 5174, 5192]
    order = [280, 576, 256, 294, 318]
    replies = [next(d for d in order if not accepts(d) >> IDX[j] & 1) for j in choices]
    fig, ax = plt.subplots(figsize=(7.2, 1.35))
    ax.set(xlim=(-.56, 7.8), ylim=(-.86, .95))
    ax.axis("off")
    for i, (p, r) in enumerate(zip(choices, replies, strict=True)):
        ax.plot([i-.44, i+.56], [0, 0], color=GRID, zorder=0)
        text(ax, i, .4, p, 8.7, bold=True)
        ax.plot(i, 0, "o", ms=5.2, color=RUST)
        text(ax, i, -.37, r, 8.8, RUST)
    for book, j, y in [(65, 11345, .54), (96, 8449, -.54)]:
        ds = concrete(proof["books"][book])
        check(set(order) <= ds and solutions(ds) == 1 << IDX[j], "counterexample")
        ax.plot([5.55, 5.95, 6.08], [0, y, y], color=GRAY, lw=1.3)
        text(ax, 6.20, y, f"{book}   →   {j}", 9, GREEN, "left", True)
    save(fig, "repair")


def adverse():
    _, s, support = universe()
    proof = load(PROOF, DIGEST)
    sets = [concrete(group) for group in proof["books"]]

    def price(loss, ds):
        state = s
        for k in range(1, 9):
            j = move(state, loss)
            d = next((r for r in ds if not accepts(r) >> IDX[j] & 1), None)
            if d is None:
                return k
            state &= support[d]
        raise ArithmeticError("no solution")

    pairs = Counter()
    for pre, i in audit_proof(proof):
        ds = [*pre, *sorted(sets[i]-set(pre))]
        pairs[price(39, ds), price(26, ds)] += 1
    check(sum(x*n for (x, y), n in pairs.items()) == 1211 and
          sum(y*n for (x, y), n in pairs.items()) == 1016, "stress results")
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(6.98, 1.87), gridspec_kw={"wspace": .44})
    ax.set_title("A    Calls on the same path", loc="left", pad=8)
    ax.set(xlim=(2.5, 8.5), ylim=(1.5, 7.5), xlabel="Late block", ylabel="Learned")
    ax.set_xticks(range(3, 9))
    ax.set_yticks(range(2, 8))
    ax.tick_params(length=0)
    ax.grid(color=GRID, lw=.45)
    ax.plot([2, 8], [2, 8], color=GRAY, ls="--", zorder=0, lw=1)
    for (x, y), n in pairs.items():
        ax.scatter(x, y, c=GREEN if x > y else BLUE, s=110+4.1*n, zorder=3, linewidths=0)
        text(ax, x, y, n, 7, "white", bold=True)
    bx.set_title("B    Calls over 212 paths", loc="left", pad=8)
    bx.set(xlim=(0, 1500), ylim=(-.59, 2.56))
    bx.spines["left"].set_visible(False)
    bx.set_yticks([2, 1, 0], ["Late", "Guard", "Learned"])
    bx.set_xticks([0, 500, 1000])
    bx.tick_params(length=0)
    bx.grid(axis="x", color=GRID, lw=.45)
    costs = report("routed/guard-use")["stress"]["costs"]
    for y, k, c in [(2, "late", BLUE), (1, "guard_late", GRAY), (0, "learned", GREEN)]:
        value = costs[k][2]
        bx.barh(y, value, height=.54, color=c)
        text(bx, value+45, y, f"{value:,}", 8.7, c, "left", True)
    save(fig, "adverse")


def transfer():
    data = report("field/totals")
    a, b = data["results"]
    fig, ax = plt.subplots(figsize=(6.25, 1.94))
    ax.set(xlim=(238, 417), ylim=(-.7, 5.7), xlabel="Total loss on 177 primary cases")
    tags = ["plain", "signed", "pair", "field", "clean_pool", "unplanned"]
    ax.set_yticks(list(range(6))[::-1],
                  ["No learning", "Signed", "Add two families", "Balanced", "Pooled", "No planner"])
    ax.grid(axis="x", color=GRID, lw=.65)
    ax.tick_params(length=0)
    ax.spines["left"].set_visible(False)
    for y, k in enumerate(tags[::-1]):
        first, other = [study["primary"][k][0] for study in (a, b)]
        ax.plot([first, other], [y, y], color=GRAY, lw=1.5)
        ax.plot(first, y, "o", color=BLUE, ms=5.5)
        ax.plot(other, y, "|", color=RUST, mew=2, ms=9)
        text(ax, max(first, other)+4, y, f"{first} / {other}", 8.8, align="left")
    save(fig, "checkpoint")


def curriculum():
    data = report("routed/priority")
    pairs = ["subset4/plain", "subset5/subset4", "subset7/subset5",
             "clean_pool/subset7", "clean_pool/subset11"]
    labels = ["Triangle first", "Then Drop", "Then Exchange", "Then Bucket", "Triangle last"]
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(6.82, 1.86), gridspec_kw={"wspace": .14})
    for axis, key, desc in ((ax, "primary", "A    177 primary tasks"),
                            (bx, "strict", "B    105 new solution sets")):
        axis.set_title(desc, loc="left", pad=9)
        axis.set(xlim=(-14, 117), ylim=(-.55, 4.6), xlabel="Calls saved")
        axis.tick_params(length=0)
        axis.set_yticks(range(5), labels[::-1] if axis is ax else [""]*5)
        axis.set_xticks([0, 25, 50, 75, 100])
        axis.axvline(0, c=INK, lw=.9)
        axis.grid(axis="x", color=GRID, lw=.4)
        axis.spines["left"].set_visible(False)
        for y, pair in enumerate(pairs[::-1]):
            a, b, mean = data[key]["differences"][pair][:3]
            c = GREEN if a > 0 else RUST if b < 0 else GRAY
            axis.plot([a, b], [y, y], lw=2.5, color=c, solid_capstyle="round")
            axis.plot(float(Fraction(mean)), y, "o", ms=5.2, color=c)
            if y != 4:
                text(axis, b+5, y, f"{a} to {b}".replace("-", "−"), 8.4, c, "left")
    save(fig, "curriculum")


if __name__ == "__main__":
    for plot in (trade, cut, mixture, repair, adverse, transfer, curriculum):
        plot()
