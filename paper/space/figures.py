"""Recreate the vector figures from definitions and the integer layout table."""
from pathlib import Path
from fractions import Fraction
from collections import Counter
import csv
import os

os.environ["MPL_IGNORE_SYSTEM_FONTS"] = "1"
import matplotlib
matplotlib.use("pdf")
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle

HERE = Path(__file__).resolve().parent
INK, BLUE, GREEN = "#132f43", "#164e7b", "#08776b"
RUST, GREY = "#aa3c10", "#41596b"
MINT, SAND, SOFT = "#b9e4dc", "#f9d8ba", "#edf3f4"
plt.rcParams.update({
    "pdf.fonttype": 42, "font.family": "DejaVu Sans", "font.size": 9,
    "text.color": INK, "axes.labelcolor": INK, "axes.titlecolor": INK,
    "axes.spines.right": False, "axes.spines.top": False, "axes.edgecolor": GREY,
    "axes.linewidth": .6, "xtick.color": GREY, "ytick.color": GREY,
    "legend.frameon": False, "hatch.linewidth": .42,
})


def save(fig, name):
    fig.savefig(HERE / (name + ".pdf"), pad_inches=.03, bbox_inches="tight",
                metadata={"CreationDate": None, "ModDate": None, "Creator": "Matplotlib"})
    plt.close(fig)


def corner():
    fig, panels = plt.subplots(1, 3, figsize=(6.22, 2.00), gridspec_kw={"wspace": .29})
    cells = {(x, y) for x in range(18) for y in range(18) if min(x, y) < 9}
    assert len(cells) == 243
    for ax, (u, v, h) in zip(panels, [(9, 9, 3), (2, 1, 126), (16, 16, 3)]):
        tiles = {(x // u, y // v) for x, y in cells}
        assert len(tiles) == h
        for x, y in sorted(tiles):
            ax.add_patch(Rectangle((u*x, v*y), u, v, fc=SAND, ec=RUST, hatch="////", lw=0))
        for x, y, w, a in [(0, 0, 18, 9), (0, 9, 9, 9)]:
            ax.add_patch(Rectangle((x, y), w, a, fc=MINT, ec="none"))
        for x, y in sorted(tiles):
            ax.add_patch(Rectangle((u*x, v*y), u, v, fc="none", ec=INK, lw=.35 if h > 3 else .78))
        end = 18 if u < 16 else 32
        ax.set(xlim=(-.1, end+.1), ylim=(-.1, end+.1), aspect="equal")
        ax.set_xticks([0, end//2, end])
        ax.set_yticks([end//2, end])
        ax.tick_params(length=0, pad=2, labelsize=8)
        ax.spines[["left", "bottom"]].set_visible(False)
        ax.set_title(f"{u} × {v}", fontweight="bold", fontsize=10, pad=5)
        ax.text(.5, -.18, f"{h} entries", ha="center", weight="bold", transform=ax.transAxes)
        ax.text(.5, -.31, f"{h*u*v} slots", ha="center", color=GREY, transform=ax.transAxes)
    save(fig, "corner")


def gaps():
    fig, (table, plot) = plt.subplots(1, 2, figsize=(6.26, 2.29),
                                     gridspec_kw={"width_ratios": [1, 1.27], "wspace": .34})
    table.set(xlim=(0, 1), ylim=(-.05, 9.35))
    table.axis("off")
    row = [1]
    for d in range(1, 37):
        row.append(min((1 + 2**(s-1))*row[d-s] for s in range(1, d+1)))
    logs = [2 if d == 2 else row[d].bit_length()-1 for d in range(2, 37)]
    for i, txt in enumerate(["d", "Best", "Round up"]):
        table.text([.08, .46, .97][i], 8.70, txt, ha="right", va="center", weight="bold")
    table.plot([0, 1], [8.17, 8.17], color=INK, lw=.65)
    for d in range(2, 10):
        best = (1 << d) - (1 << (d-logs[d-2]))
        if d % 2 == 0:
            table.add_patch(Rectangle((0, 9-d), 1, 1, fc=SOFT, ec="none"))
        for i, v in enumerate([d, best, (1 << d)-1]):
            table.text([.08, .46, .97][i], 9.50-d, str(v), ha="right", va="center",
                       color=[GREY, GREEN, INK][i], weight="bold" if i == 1 else "normal")
    ds = list(range(2, 37))
    plot.set_yscale("log", base=2)
    plot.plot(ds, [2.**(-x) for x in logs], color=GREEN, lw=1.3, marker="o", ms=2.7)
    plot.plot(ds, [2.**(-d) for d in ds], color=RUST, ls="--", lw=1.4)
    plot.set_xticks([2, 10, 20, 30, 36])
    plot.set_yticks([2.**(-n) for n in range(0, 37, 9)], ["1"] + ["2⁻⁹", "2⁻¹⁸", "2⁻²⁷", "2⁻³⁶"])
    plot.set(xlim=(1, 37), ylim=(2.**-37, 1), xlabel="Dimension")
    plot.grid(axis="y", lw=.45, color="#c2d1d7")
    plot.tick_params(length=2.6, labelsize=8.5)
    plot.set_title("Fraction saved relative to 2ᵈ", loc="left", fontsize=9.2, weight="bold")
    plot.text(24, 2.**-12, "Best", color=GREEN, weight="bold")
    plot.text(7, 2.**-25, "Round up", color=RUST, weight="bold")
    save(fig, "gaps")


def profiles():
    fig, ax = plt.subplots(figsize=(6.28, 1.82))
    ax.set(xlim=(-6.7, 26), ylim=(-.54, 4.23))
    ax.set_axis_off()
    for x, label, color in ((0, "Low half", GREEN), (9, "High half", RUST)):
        ax.text(x + 4.5, 3.78, label, color=color, ha="center", va="center", weight="bold")
    ax.text(-6.6, 3.78, "Tile side", va="center", weight="bold")
    ax.text(20, 3.78, "Factor", va="center", weight="bold")
    for i, (name, side, expr) in enumerate([("Doubled", 32, "1"), ("Unchanged", 16, "1 + z"),
                                           ("Halved", 8, "2 + z"), ("Quartered", 4, "3 + 2z")]):
        y = 2.85 - i*.98
        ax.text(-6.6, y, name, va="center")
        ax.text(20, y, expr, va="center", weight="bold")
        for t in range(18):
            ax.add_patch(Rectangle((t, y-.32), 1, .64, lw=.35, fc=MINT if t < 9 else SAND, ec="white"))
        for v in range(0, 18, side):
            ax.plot(v+.5, y, "o", color=GREEN if v < 9 else RUST, ms=5)
    save(fig, "profiles")


def savings():
    rows = list(csv.DictReader((HERE.parents[1] / "results/tiles/integer.csv").open()))
    fig, axes = plt.subplots(1, 2, figsize=(6.23, 2.07), sharey=True, gridspec_kw={"wspace": .15})
    for ax, family in zip(axes, ("rotor", "cross")):
        data = [r for r in rows if r["case"].startswith(family)]
        assert len(data) == 256
        for other, ink, style in [(False, BLUE, "-"), (True, RUST, "--")]:
            gains = Counter()
            for row in data:
                old = int(row["dyadic"])
                if other:
                    old = min(old, int(row["paths"]))
                gains[1 - Fraction(int(row["exact"]), old)] += 1
            levels = sorted(g for g in gains if g > 0)
            prices = [sum(gains[t] for t in levels if t > cut) for cut in [0] + levels]
            assert prices[0] == {"rotor": [175, 87], "cross": [126, 8]}[family][other]
            ax.step([0] + [100*float(g) for g in levels], prices, where="post", color=ink,
                    lw=1.6, ls=style, label="Better of both" if other else "Dyadic")
        ax.set_xlim(-1, 90)
        ax.set_xticks([0, 20, 40, 60, 80])
        ax.set_ylim(-5, 190)
        ax.set_yticks([0, 50, 100, 150])
        ax.grid(axis="y", lw=.45, color="#c2d1d7")
        ax.set_title(family.title(), weight="bold", fontsize=10, loc="left")
        ax.tick_params(length=2.5)
        ax.set_xlabel("Entry reduction (%)")
    axes[0].set_ylabel("Tasks above threshold")
    axes[1].legend(loc="upper right", fontsize=8.3, borderaxespad=.02)
    save(fig, "savings")


if __name__ == "__main__":
    corner()
    gaps()
    profiles()
    savings()
