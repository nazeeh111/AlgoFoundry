"""Vector figures for the paper. From the project root or the kit's anc/."""
from fractions import Fraction as F
from math import expm1, log, log2
from pathlib import Path
import json
import os
import sys

os.environ["MPL_IGNORE_SYSTEM_FONTS"] = "1"
import matplotlib
matplotlib.use("pdf")
from matplotlib import pyplot as plt
from matplotlib.ticker import NullLocator

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from algofoundry.ratio_budget import indicator, influence, minimum
from algofoundry.ratio_edits import infinitesimal, restore
from algofoundry.ratio_schedule import optimal, order_peak, prefix_peak, smooth

INK = "#102d41"
BLUE = "#215391"
TEAL = "#007567"
RED = "#b83f1f"
GREY = "#476174"
RULE = "#c2d0d6"
PALE = "#e2f1ed"
SAND = "#fae8df"
plt.rcParams.update({
    "pdf.fonttype": 42, "font.family": "DejaVu Sans", "font.size": 9,
    "text.color": INK, "axes.labelcolor": INK, "axes.titlecolor": INK,
    "axes.spines.right": False, "axes.spines.top": False, "axes.edgecolor": GREY,
    "axes.linewidth": .65, "xtick.color": GREY, "ytick.color": GREY,
    "legend.frameon": False, "legend.fontsize": 8, "legend.handlelength": 2,
    "axes.titleweight": "bold", "axes.titlesize": 10, "xtick.labelsize": 8,
    "ytick.labelsize": 8, "axes.axisbelow": True,
})


def save(fig, name):
    fig.savefig(HERE/(name+".pdf"), pad_inches=.04, bbox_inches="tight",
                metadata={"CreationDate": None, "ModDate": None, "Creator": "Matplotlib"})
    plt.close(fig)


def pair(left, right, height=2.1, gap=.34):
    fig, (a,b) = plt.subplots(1, 2, figsize=(6.25, height),
                              gridspec_kw={"wspace": gap})
    for ax, label in ((a, left), (b, right)):
        ax.set_title(label, loc="left", pad=8)
        ax.tick_params(length=3)
        ax.grid(axis="y", color=RULE, linewidth=.42)
    return fig, a, b


def first():
    fig, a, b = pair("A   One exact correction", "B   All eight corrections", 2.02)
    n, d = 8, F(1, 100)
    row = smooth(n, d)
    ys = [float(indicator(restore(row, [i]))) for i in range(n)]
    for ax in (a,b):
        ax.axhline(1, color=INK, lw=1.05, ls=(0, (4, 2)))
        ax.axhspan(0, 1, color=PALE, zorder=-3)
        ax.set_ylim(0, 2.96 if ax is a else 1.66)
    a.bar(range(n), ys, color=[RED if s >= 1 else TEAL for s in ys], width=.74, zorder=2)
    a.set(xlim=(-.65, 7.65), xticks=range(n), yticks=[0, 1, 2], xlabel="Ratio index",
          ylabel="Leakage × 2")
    a.text(5, ys[5]+.09, f"{ys[5]:.2f}", ha="center", color=RED, weight="bold")
    a.text(-.28, 1.14, "Safety limit", color=INK, fontsize=8)
    cost, path = optimal(row)
    assert cost == F(515, 797)
    for order, name, colour, line, marker in [
            (range(n), "Increasing", BLUE, "--", "o"),
            (path, "Optimal", RED, "-", "s")]:
        heights = [float(2*v) for v in order_peak(row, order)]
        b.plot(range(n+1), heights, color=colour, ls=line, marker=marker, ms=3.4,
               lw=1.45, label=name)
    b.set(xlim=(-.25, 8.25), xticks=[0,2,4,6,8], yticks=[0,.5,1,1.5],
          xlabel="Number of corrections")
    b.legend(loc="upper left", borderaxespad=.2, handlelength=1.5)
    b.text(.10, .79, "Certified", color=TEAL, weight="bold", fontsize=8)
    save(fig, "correction")


def budget():
    fig, a, b = pair("A   Required precision", "B   Most sensitive positions", 2.02)
    ns = list(range(1, 65))
    common = [-log2(expm1(log(1.5)/n)) for n in ns]
    single = [log2(2*max(influence(n))) for n in ns]
    independent = [log2(3**n-1) for n in ns]
    for v, c, ls, name in ((independent, BLUE, "-", "All independent"),
                           (single, RED, "--", "One bad step"), (common, TEAL, ":", "Shared error")):
        a.plot(ns, v, color=c, lw=1.6, ls=ls, label=name)
    a.set(xlim=(1,64), ylim=(0,106), xticks=[1,16,32,48,64],
          yticks=[0,25,50,75,100], xlabel="Order", ylabel="−log₂ of sharp threshold")
    a.legend(loc="upper left", borderaxespad=0)
    n = 32
    w = influence(n)
    m = w.index(max(w))
    plan = minimum(n, F(1, 2**46))
    b.axvspan(plan.left-.5, plan.stop-.5, color=SAND, lw=0, zorder=-1)
    b.bar(range(n), [v/w[m] for v in w], width=.81,
          color=[RED if plan.left <= j < plan.stop else BLUE for j in range(n)])
    b.set(xlim=(-.5,31.7), xticks=[0,8,16,21,26,31], xlabel="Ratio index at order 32",
          ylim=(0,1.23), yticks=[0,.5,1])
    b.text(m, 1.055, "Peak at 21", color=RED, ha="center", fontsize=8, weight="bold")
    b.text(.7, .78, "Relative\ninfluence", color=GREY, fontsize=8)
    print("order 32 at 46 bits", plan)
    save(fig, "sensitivity")


def scaling():
    fig, a, b = pair("A   Exact ratios needed", "B   Cost of partial edits", 1.94, .42)
    def f(x):
        return x - (x*log2(x) if x else 0) - ((1-x)*log2(1-x) if x<1 else 0)
    mesh = sorted([f((i+.5)/40000) for i in range(40000)])
    from bisect import bisect_right
    x = [i/200 for i in range(321)]
    a.plot(x, [1-bisect_right(mesh, t)/len(mesh) for t in x], lw=1.8,
           label="Limit", color=INK)
    for n, c, marker, step in ((32, RED, "o", 2), (128, TEAL, "v", 8)):
        ix = list(range(0, (8*n)//5+1, step))
        y = [minimum(n, F(1,1 << j)).protected/n for j in ix]
        a.plot([j/n for j in ix], y, color=c, marker=marker, ms=3.2,
               lw=0, label=f"Order {n}", markeredgewidth=.6, mfc="white" if n==32 else c)
    a.set(xlim=(-.025,1.65), xticks=[0,.4,.8,1.2,1.6], yticks=[0,.25,.5,.75,1],
          xlabel="−log₂(error bound) / order", ylabel="Fraction protected", ylim=(-.04,1.07))
    a.legend(loc="lower left", borderaxespad=.12, handlelength=1.45)
    ns = range(5,151)
    inc = [float(prefix_peak(n)[1]) for n in ns]
    single = [1+max(influence(n))/n for n in ns]
    every = [float(infinitesimal(n)) for n in ns]
    b.plot(ns, [t/p for t,p in zip(every,inc)], color=RED, lw=1.7, label="Any subset")
    b.plot(ns, [t/p for t,p in zip(single,inc)], color=BLUE, lw=1.65, ls="--", label="One edit")
    b.set(xlim=(5,150), ylim=(0,16.2), xticks=[5,50,100,150], yticks=[0,4,8,12,16],
          xlabel="Order", ylabel="Relative to increasing order")
    b.legend(loc="upper right", bbox_to_anchor=(1.02,.58), borderaxespad=.15)
    save(fig, "scaling")


def learned():
    fig, a, b = pair("A   First sensor choice", "B   Worst-case certificate", 2.1, .38)
    data = json.loads((ROOT/"results/ratios/study.json").read_bytes())
    groups = data["first_choice"]
    series = [("neural", "Neural", RED, "o", "-"), ("snapped", "Rounded", BLUE, "s", "--")]
    orders = list(range(2,11))
    a.axhline(100, color=TEAL, lw=1.8, label="Exact", zorder=1)
    for key, title, colour, dot, line in series:
        a.plot(orders, [100*groups[str(i)][key]/groups[str(i)]["learned"] for i in orders],
               ls=line, color=colour, marker=dot, ms=4, lw=1.35, label=title,
               mfc="white" if key=="snapped" else colour)
        nonzero = [(j, F(data["orders"][str(j)][key]["indicator"])) for j in range(2,17)]
        xs, ys = zip(*[(j, float(z)) for j, z in nonzero if z])
        b.plot(xs, ys, color=colour, marker=dot, ms=3.5, lw=1.4, ls=line, label=title)
    a.set(xticks=orders, xlim=(1.7,10.25), ylim=(-4,108), yticks=[0,25,50,75,100],
          xlabel="Order", ylabel="Responsive choices (%)")
    a.legend(loc="lower left", borderaxespad=.15, handlelength=1.5)
    b.set_yscale("log")
    b.axhspan(.03, 1, fc=PALE, zorder=-2)
    b.axhline(1, lw=1.05, ls=(0,(4,2)), color=INK)
    b.set(xlim=(1.4,16.5), xticks=[2,5,7,10,13,16], xlabel="Order",
          ylim=(.03,100000), ylabel="Leakage × 2")
    b.yaxis.set_minor_locator(NullLocator())
    b.set_yticks([.1,1,10,100,1000,10000], ["0.1","1","10","100","1k","10k"])
    b.text(7.75, .115, "Certified", color=TEAL, weight="bold", fontsize=8)
    b.text(2, 12000, "Zero values omitted", color=GREY, fontsize=8)
    save(fig, "learned")


if __name__ == "__main__":
    first()
    budget()
    scaling()
    learned()
