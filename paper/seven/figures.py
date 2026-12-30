"""Generate the paper figures from the archived witnesses and journal."""
from collections import Counter
from itertools import product
from math import comb, log2
from pathlib import Path
import json
import os
import sys

os.environ["MPL_IGNORE_SYSTEM_FONTS"] = "1"
import matplotlib
matplotlib.use("pdf")
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from verification.quiet_game import DELTA, read, accepts, UNIVERSE, check
from verification.quiet_orders import DATA, EXPECTED, load, primaries
from verification.quiet_panel import NAMES, marks

INK, GRAY, GRID, OFF = "#192f3b", "#486170", "#c6d4d7", "#eaf0ef"
TEAL, BRICK, BLUE, VIOLET = "#006e63", "#a93b22", "#255b95", "#52427d"
plt.rcParams.update({"pdf.fonttype": 42, "font.family": "DejaVu Sans", "font.size": 9,
    "text.color": INK, "axes.labelcolor": INK, "axes.titlecolor": INK,
    "axes.spines.right": False, "axes.spines.top": False, "axes.edgecolor": GRAY,
    "axes.linewidth": .65, "xtick.color": GRAY, "ytick.color": GRAY,
    "legend.frameon": False, "legend.fontsize": 8, "legend.handlelength": 1.6,
    "xtick.labelsize": 8, "ytick.labelsize": 8, "axes.axisbelow": True,
    "axes.titleweight": "bold", "axes.titlesize": 10, "axes.unicode_minus": True})


def save(fig, name):
    fig.savefig(HERE / (name + ".pdf"), pad_inches=.06, bbox_inches="tight",
                metadata={"CreationDate": None, "ModDate": None, "Creator": "Matplotlib"})
    plt.close(fig)


def frame(ax, title, grid="y"):
    ax.set_title(title, loc="left", pad=10)
    ax.tick_params(length=2.5)
    ax.grid(axis=grid, color=GRID, linewidth=.45)


def dot(w, x):
    return sum(a*b for a, b in zip(w, x, strict=True))


def hard(upper, profile):
    causes = [[0]] + [[i] for i in range(1, 16)] + profile["groups"]
    flags = [marks(q) for q in causes]
    rows = [[j for j, q in enumerate(causes) if m in q] for m in range(16)]
    histories = []
    for path in product(range(4), repeat=4):
        route = [sum(1 << b for b, x in enumerate(path) if x == i) for i in range(4)]
        for labels in product(*(rows[m] for m in route)):
            histories.append((labels[path[0]], set(labels) - {0, labels[path[0]]}))
    check(len(histories) == 2812, "hard case")
    state = (1 << len(upper["menu"])) - 1
    masks = {d: int(s, 16) for d, s in upper["replies"]}
    policy = {int(s, 16): w for s, _, w in upper["policies"]["trained"]}
    sizes, failures = [], []
    for w, reply in profile["trajectory"]:
        check(w == policy[state], "unrecognized state")
        score = [dot(w, f) for f in flags]
        errors = sum(any(score[j] >= score[i] for j in others) for i, others in histories)
        sizes.append(state.bit_count())
        failures.append(errors)
        if reply is not None:
            check(dot(w, reply) <= 0, "invalid rejection")
            state &= masks[DELTA.index(tuple(reply))]
    print("Remaining envelopes", sizes, "incorrect histories", failures)
    fig, axes = plt.subplots(1, 2, figsize=(6.45, 1.70), gridspec_kw={"wspace": .26})
    for ax, values, col, name, top in zip(
            axes, [sizes, failures], [TEAL, BRICK],
            ["A    Possible envelopes", "B    Histories lacking a strict win"], [89, 353], strict=True):
        xx = range(1, 8)
        ax.set(xlim=(.60, 7.4), ylim=(-.025*top, top), xlabel="Submission")
        ax.set_xticks(xx)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.set_title(name, loc="left", pad=6)
        ax.tick_params(length=0)
        ax.vlines(list(xx), 0, values, lw=1.0, color=GRID)
        ax.plot(list(xx), values, marker="o", color=col, lw=1.8, ms=4.3)
        for x, y in zip(xx, values, strict=True):
            dx, dy = 0, .058
            if ax is axes[0] and x == 2:
                dx, dy = .22, .095
            if ax is axes[1] and x in (2, 4):
                dy = -.119
            if ax is axes[1] and x in (6, 7):
                dx, dy = .16, .083
            ax.text(x+dx, y+dy*top, str(y), weight="bold", size=8.5,
                    ha="center", color=col, bbox=dict(fc="white", ec="none", pad=.25))
    save(fig, "path")


def pair(profile):
    # The private symbol of D is added on a third site. Site four is empty.
    groups = profile["groups"]
    pair = [[3, 6], [4, 5]]
    check(all(t in groups for t in pair), "pair unavailable")
    w = profile["trajectory"][-1][0]
    xo, yo = map(marks, pair)
    fig, ax = plt.subplots(figsize=(6.45, 1.53))
    ax.axis("off")
    ax.set(xlim=(0, 14), ylim=(0, 3.7))
    for x, title in [(0, "Reading"), (1.96, "Possible causes"), (5.48, "Six tests"),
                     (11.47, "Old"), (12.93, "Final")]:
        ax.text(x, 3.36, title, size=9.0, weight="bold", va="center")
    for y, text, causes, v in [(2.06, "x", "AB or BC", xo), (.94, "y", "C or AC", yo)]:
        ax.text(.08, y, text, va="center", style="italic", size=11)
        ax.text(1.96, y, causes, va="center", size=9)
        for j, on in enumerate(v):
            x = 5.49 + j*.91
            ax.add_patch(Rectangle((x, y-.43), .79, .86,
                                   facecolor=TEAL if on else OFF, edgecolor="none"))
            ax.text(x+.395, y, str(on), ha="center", va="center", size=8.5,
                    weight="bold" if on else "normal", color="white" if on else GRAY)
            if y < 1:
                ax.text(x+.395, .13, ("M", "N")[j % 2]+str(1+j//2),
                        ha="center", va="center", color=GRAY, size=7.5)
        for x, rule, c in [(11.83, (2, -1, 1, 0, 0, 0), GRAY), (13.37, w, BLUE)]:
            ax.text(x, y, str(dot(rule, v)), weight="bold", color=c,
                    ha="center", va="center", size=10)
    ax.axhline(2.94, color=GRAY, lw=.6)
    save(fig, "readings")


def root(proof):
    # The root replies apply to disjoint subsets only after imposing the
    # displayed priority. Count distinct descendants by their witness indices.
    leaves = [{j} for j in range(len(proof["books"]))]
    heights, paths = [0]*len(leaves), [1]*len(leaves)
    for branch in proof["nodes"]:
        leaves.append(set().union(*(leaves[j] for d, j in branch)))
        heights.append(1+min(heights[j] for d, j in branch))
        paths.append(sum(paths[j] for d, j in branch))
    fig, ax = plt.subplots(figsize=(6.43, 1.89))
    ax.set(xlim=(0, 14.9), ylim=(-.5, 3.77))
    ax.axis("off")
    alive = UNIVERSE
    for x, title in [(0, "Failed test"), (3.55, "First applicable reply"),
                     (9.86, "Leaves"), (11.75, "Paths"), (13.50, "Depth")]:
        ax.text(x, 3.28, title, weight="bold", size=9.3)
    ax.axhline(2.98, color=GRAY, lw=.7)
    for n, (d, j) in enumerate(proof["nodes"][-1]):
        y = 2.36-1.08*n
        taken = (alive & ~accepts(d)).bit_count()
        alive &= accepts(d)
        label = {368: "e + f ≤ 0", 351: "−d − e − f ≤ 0", 292: "d − b ≤ 0"}[d]
        ax.text(0, y, label, size=9.1, va="center")
        ax.add_patch(Rectangle((3.58, y-.23), 4.76, .46, color=OFF, ec="none"))
        ax.add_patch(Rectangle((3.58, y-.23), 4.76*taken/644, .46, color=BLUE, ec="none"))
        ax.text(9.36, y, str(taken), ha="right", weight="bold", va="center", size=9, color=BLUE)
        for x, v in zip([10.75, 12.50, 14.30], [len(leaves[j]), paths[j], heights[j]], strict=True):
            ax.text(x, y, f"{v:,}", ha="right", va="center", size=9)
        print("root branch", d, j, taken, len(leaves[j]), paths[j], heights[j])
    check(not alive and paths[-1] == 2573, "root certificate")
    save(fig, "root")


def progress(records):
    tasks = [(i, row) for i, row, ok in primaries() if ok]
    selectors = ["initial", "after2", "after3", "after4", "frequency", "memory", "last", "informed"]
    labels = ["Initial", "Two", "Three", "Four", "Frequency", "Retrieval", "Last only", "Informed"]
    fig, ax = plt.subplots(figsize=(6.45, 2.72))
    ax.axis("off")
    ax.set(xlim=(-8.6, 45.6), ylim=(-1.4, 9.0))
    palette = ("#f0f4f4", "#bbe0d7", "#6db9ae", "#2e8988", "#226166",
               "#274867", "#243256", "#161b46", BRICK)
    for r, (method, label) in enumerate(zip(selectors, labels, strict=True)):
        y, total = 7-r, 0
        ax.text(-.4, y+.39, label, color=INK, size=8.4, ha="right", va="center")
        for c, (_, row) in enumerate(tasks):
            tag, path = row["runs"][NAMES.index(method)]
            cost = len(path) if tag == "solved" else 9
            total += cost
            ax.add_patch(Rectangle((c, y), .92, .87, color=palette[cost-1], ec="none"))
        ax.text(45.28, y+.39, str(total), size=8.4, weight="bold", ha="right", va="center")
    counts = Counter(row["book"]["key"][0] for _, row in tasks)
    left = 0
    for family, size in counts.items():
        ax.text(left+size/2, 8.34, family.capitalize(), ha="center", size=8.1, weight="bold")
        if left > 0:
            ax.plot([left-.04, left-.04], [-.07, 7.96], lw=.9, color=INK)
        left += size
    ax.text(45.28, 8.34, "Cost", ha="right", size=8, weight="bold")
    ax.text(-.42, -.91, "Trial", va="center", size=8.2, ha="right", color=GRAY)
    for x, color in enumerate(palette):
        ax.add_patch(Rectangle((x*4.0, -1.22), 1.7, .62, color=color, ec="none"))
        ax.text(x*4+2.1, -.91, str(x+1) if x < 8 else "No hit (+9)", va="center", size=8, color=GRAY)
    save(fig, "trial")


def gap(records):
    pairs = [("after4", "Four"), ("game_trained", "Seven, value"),
             ("last", "Last only"), ("frequency", "Frequency"),
             ("memory", "Retrieval"), ("game_frequency", "Seven, frequency")]
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.42, 2.16),
                               gridspec_kw={"wspace": .60, "width_ratios": [1, 1.24]})
    for y, (tag, label) in enumerate(reversed(pairs)):
        count, hits, changed, low, high, p, q = records["totals"][tag]
        a.plot([low, high], [y, y], color=BLUE, lw=1.6, marker="|", ms=9)
        a.plot(p/q, y, "o", color=BRICK, ms=4.3, zorder=3)
    a.set_yticks(range(6), [label for _, label in reversed(pairs)])
    a.set(xlim=(61.61, 66.4), ylim=(-.55, 5.55), xlabel="Total cost")
    a.set_xticks(range(62, 67))
    a.spines["left"].set_visible(False)
    frame(a, "A    All feedback orders", "x")
    a.tick_params(axis="y", length=0)
    follow = json.loads((ROOT / "results/routed/seven-analysis.json").read_bytes())
    cases = [(follow["table"]["worst_total"], "Adaptive"), (follow["coverage"]["fixed_cost"], "Fixed"),
             (follow["locked"]["worst_total"], "Keep first"), (64, "Four")]
    for j, (v, tag) in enumerate(cases):
        color = BRICK if j == 3 else TEAL
        b.bar(j, v-42, color=color, width=.65)
        b.text(j, v-41.55, str(v-42), size=8.2, ha="center", color=color, weight="bold")
    b.set(ylim=(0, 25), ylabel="Proposals beyond 42")
    b.set_yticks([0, 5, 10, 15, 20])
    b.set_xticks(range(4), [x[1] for x in cases], rotation=22, ha="right")
    frame(b, "B    Cost above one per task")
    save(fig, "orders")


def silence():
    fig, ax = plt.subplots(figsize=(6.44, 1.94))
    k = range(2, 62)
    upper = [sum(comb(63, i) for i in range(1, 63-c)) for c in k]
    lower = [max(t*sum(comb(61-2*t, j) for j in range(62-c))
                 for t in range(1, c//2+1)) for c in k]
    check(all(b <= a <= 16*b for a, b in zip(upper, lower, strict=True)), "bounds")
    ax.fill_between(k, list(map(log2, lower)), list(map(log2, upper)), color="#c6e6e1")
    ax.plot(k, list(map(log2, upper)), lw=1.6, color=TEAL, label="Upper bound")
    ax.plot(k, list(map(log2, lower)), lw=1.3, ls="--", color=BLUE, label="Best constructed lower bound")
    ax.set_xticks([2, 12, 22, 32, 42, 52, 61])
    ax.set_yticks([0, 10, 20, 30, 40, 50, 60])
    ax.set(xlim=(2, 61), ylim=(0, 68), xlabel="Number of nonquiet sites among 64 events",
           ylabel="log₂ questions")
    ax.grid(axis="y", color=GRID, lw=.45)
    ax.legend(loc="lower left", borderaxespad=.4)
    save(fig, "silence")


if __name__ == "__main__":
    upper, proof = read()
    profile = json.loads((ROOT / "results/routed/game-deploy.json").read_bytes())["meta"]["profile"]
    records = load(DATA, EXPECTED)
    hard(upper, profile)
    pair(profile)
    root(proof)
    progress(records)
    gap(records)
    silence()
