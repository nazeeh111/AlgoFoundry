# How much does an exact answer cost near the transition?

A [uniform approximation](compressed-objective.md) certified the exact
minimum in 18 of 18 stress cases, including five that needed a second
pass. The [earlier method](wide-certificate.md) proved eight of these
minima much faster. Outside this selected panel, the uniform guarantee
has a gap in the tolerance, and the earlier method proves an exact
answer on a set of widths of natural density one. Neither theorem
promises an exact minimum in polynomial time at **every** width.

The [plan](https://github.com/nazeeh111/AlgoFoundry/commit/7c8ee0d8259489966088a8b9f704dfc9cf45c7c1)
and [solver](https://github.com/nazeeh111/AlgoFoundry/commit/e45294a858c0f571e1fb55659a42301f5cb588f5)
were public before the new trials. We kept the signed scores and
thresholds from the real-vs-integer derivation. The model weights
were not used in this calculation.

## Eighteen new widths

For $X=2^r$ start at the integer nearest to
$X+4+\sqrt{2t_*}\,X^{1/4}$. Include that width and its two
neighbors. The plan fixes the rounded value used for selecting
the widths. In the table entries are ordered left, middle, right.
Parentheses mark an upper bound with no previous-depth exclusion.

| r | Phase calculation | Polynomial at p = 16 | After the p = 32 follow-up |
|---:|---|---|---|
| 24 | (51), (52), 61 | 48, 50, 61 | 48, 50, 61 |
| 32 | (68), 81, 81 | 66, 81, 81 | 66, 81, 81 |
| 40 | (85), 101, 101 | 84, 101, 101 | 84, 101, 101 |
| 48 | (102), (105), 121 | 100, (121), 121 | 100, 102, 121 |
| 56 | (119), (121), 141 | 118, (141), 141 | 118, 118, 141 |
| 64 | (136), (137), 161 | (161), (161), (161) | 134, 134, 161 |

The [middle width at 64](../results/compressed/critical-64-1.json)
is 18,446,744,073,709,593,076. At the next width the denominator
must be $2^{27}$ times larger. We change the reproduction degree
along with the number of observations. A separate
[fixed-width experiment](sensitivity.md) increases the denominator
by $2^{19}$ by tightening the allowance alone.

The central-band solver qualified under the 100,000-term limit
only for the first three widths. It gave the same minima. The
full-row solver was excluded from this panel by the ban on
expansion. The largest primitive polynomial coefficient used in
the new method had 16,275 bits. The largest retained series had
187 terms, giving degree 372 in the centered index.

## Costs and older observations

The [recorded costs](../results/compressed-cost/) in seconds are
from one heavily shared CPU. Setup constructs the polynomial
objectives. Checking uses a different basis, direct signs and
the proposed median indices. The full-row and central-band costs
of the earlier experiments are accounted separately.

| Method | Widths | Setup CPU | Solve CPU | Check CPU | Combined elapsed |
|---|---:|---:|---:|---:|---:|
| Phase, including constant setup | 18 | included | .0538 | .0017 | .431 |
| Central band, including setup | 3 | included | 2.814 | 1.452 | 62.19 |
| Polynomial, p = 16 | 18 | 1.101 | 31.059 | 1.972 | 749.48 |
| Refinement, p = 32 | 5 | 2.116 | 38.149 | 2.997 | 838.04 |
| Polynomial on exposed cases, p = 16 | 118 | 5.278 | 13.669 | 2.143 | 352.85 |

The exposed cases include all 74 former upper bounds, all 30 later
neighboring measurements and 14 overlaps from the [window study](window-results.md).
All 118 proofs agreed. The approximation did not use their depths.
During the timed exercises a session interruption left 15 complete
new records with paired clocks. The remaining cases resumed against
the original [source revision](https://github.com/nazeeh111/AlgoFoundry/tree/e45294a858c0f571e1fb55659a42301f5cb588f5).
Clocks sum completed calls and exclude interrupted work. None of
the times measure applying the resulting filter to the full input.

## Independent verification

An [internal review](../reviews/compression-review.md) reproduced
three cases with forward differences and found an issue with reader
cost on malformed inputs. The [repair](../reviews/compression-disposition.md)
tightened the initial size tests and accepted rational syntax. All
historical records retain the original checksums. Regenerating the
panel now gives identical case files and a changed reader digest
in `inputs.json`. The panel reader verifies this exact change between
manifests and uses the hardened reader to recheck every result.
The [report](../results/compressed-verified.json) includes all depths,
costs and peak sizes.

```sh
python3 -I verification/compressed.py results/compressed/critical-64-1.json
python3 -I verification/compressed.py results/compressed/critical-64-2.json
python3 -m algofoundry.compressed 1099511628427 --out build/filter.json
python3 -I verification/compressed.py build/filter.json
sh tools/reproduce.sh compressed
```

The last command regenerates the entire panel and compares the
independent report using the archived clocks. To measure local
time, pass a new directory to `--cost` when running
`python3 -m bench.compressed --out build/new-cases --cost build/new-times`.
