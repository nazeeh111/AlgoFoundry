# Recover every replacement policy after a single failed experiment

[Implementation](../src/replacements.hpp) ·
[Independent comparisons](../bench/replacements.cpp) ·
[Historical paths](../verification/replacements.py) ·
[Counts](../results/committee/replacements.json) ·
[Initial timings](../results/committee/replacement-times.json) ·
[Revised timings](../results/committee/strict-times.json)

The [two-level test](committee.md) determines the new optimum value
after each possible failure. The adaptive agent in the
[coding experiment](air-results.md) also needs the program that would
replace the current one. It breaks ties by counting how many rows
would receive a different ordered pair. That number can be positive
when the change in value is zero.

We can recover every replacement together. This calculation gives a
worst-case saving in work for batches that fit in a machine word.
**The initial implementation cost more CPU time on the actual inputs.**
Across eight paired runs it took a median of 1.222 times as much CPU
as a careful loop over separate replacements. Both routines
reproduced all 4,120 purchases. A revision stopped tracking
rows as soon as they attained the previous minimum. Its median ratio
was 0.999, with four wins and four losses. We have no evidence of a
practical speed advantage here.

## Why one more level matters

Imagine one row with actions $(b,c)$ and $(a,b)$ in that tie order.
The known failures are $b,c$. The second action is the unique minimizer
at zero. If $a$ fails too, the cost rises to two and the first action wins.
An action initially two units behind can become the canonical winner.
Discarding it preserves the minimum value but could change the
measurement of movement. The example is a single-row menu, independent
of any choice of chart coordinates.

## Three levels per side suffice

There are $n$ rows, $s$ legal cuts and $a$ actions in a fixed tie order.
Choose a constant or a pair of actions on opposite sides of a cut.
The loss is additive across rows. Prefer a constant on a tie, then
earlier cuts and earlier actions within the cut. Test IDs are local to a
row. Each action selects **two distinct tests** in each row. Its
charge is the number
of failed attempts before the first presumed success, or two if both fail.

**Claim.** Given the disclosed failures, we can compute the current
canonical optimum, the canonical optimum after every one additional
rejection, and all row displacement counts in

$$
 O(na+(s+1)(a+n)+n^2)
$$

word operations, with $O(a+s+n)$ auxiliary words plus a failure lookup
table. Here an $n$-bit mask fits one word, counts, costs and indices
fit in words and population count takes constant time. Include an
additional term for initializing the failure lookup table. The native
implementation supports $1\le n\le16$. Its input includes the materialized
action matrix, side masks and proposal descriptors.

*Proof.* At most one unpriced test per row can change the current optimum.
If the winning program would never reach a test, its cost is unchanged
when that test becomes a failure. All competing costs can only increase.
The incumbent still wins even under the original tie rule. We can compute
the same response on the superset of current offers before masking
earlier successful purchases.

First solve the ordinary problem. For each action make a row mask of
first failures and a second mask of double failures. The side cost is
the sum of the two population counts restricted to that side. A scan of
the actions gives each side its minimum and earliest minimizer.

For action $j$ form two more masks. $H_j$ marks rows where the action
would reach the same offer as the current global winner. $T_j$ marks
those where it would reach this offer first and its retry would also
fail. A rejection in row $i$ increases the action's loss in that row by

$$
  [i\in H_j]+[i\in T_j].
$$

Consider one side with minimum $v$. After any single rejection its
minimum lies between $v$ and $v+2$ because the previous minimizer is
still admissible. For each level $v,v+1,v+2$ store a mask of rows for
which no attaining action has been seen. Scan actions in their
original order. Intersect each mask with the appropriate one of
$\overline{H_j}$, $H_j\setminus T_j$, or $T_j$ according to the
required increment. Ignore increments outside the range zero to two.
For each set bit of the intersection, record $j$ and clear the bit.
The first assignment at a level is permanent. There are at most
$3n$ such assignments on a side. At the end of the scan the first
occupied level gives the new minimum and its earliest action.

This costs $O(a+n)$ per side. Equivalently, one can leave out all
rows where the old side minimizer already avoids the hit. Only one
side can change at a time. Combine its new choice with the other
side's old choice, consider constants first, visit cuts in order
and update on strict improvement only. Each row has its own running
winner. A cut can be skipped for that row whenever the original cut
price cannot beat the current alternative. Finally compare at most
$n$ winning alternatives to the incumbent on $n$ rows. This proves
the claim. The lateral arrays can be reused for each cut. ∎

For $n$ exceeding a machine word the mask operations cost multiple
word steps. In particular the bound does not assert an asymptotic
speedup at fixed machine width as $n$ grows without limit.

## Stop as soon as a level is settled

The [first implementation](https://github.com/nazeeh111/AlgoFoundry/blob/1964d6b051390ea8497bc93b47adf315cf184eb6/src/replacements.hpp)
stores the first action separately for all three levels. The current
one keeps just the best action so far. For each side it initializes
three masks to the rows where the old minimizer would be hit. Mask
$B_k$ means that the best excess above the old minimum among actions
visited so far is **strictly greater** than $k$. An empty prefix has
infinite excess.

When the next action would have excess $e$ for a row, update the
stored action precisely if the row is in $B_e$, for $e=0,1,2$.
Remove the row from all $B_k$ with $k\ge e$. Larger excesses are
irrelevant. The bit operations use the three penalty categories
from the proof. The test is strict, so the earliest action survives
ties. Once $B_0$ is empty that side is settled. At most three strict
improvements per row still suffice.

## Audit and negative result

The synthetic test visits all 56,160 subsets of failures across 48
small menus with up to four rows. It checks 185,516 responses including
a change of selected action at a two-unit jump. For each potential
offer the test compares the joint implementation, an implementation
that isolates the affected side, an ordinary refit after inserting
the failure, and the exact two-level value formula. The two native
paths share the input representation. The ordinary refit uses a
different minimization routine. The [Python enumeration](../tests/test_committee.py)
also explicitly constructs all pairs of actions on a small fixture.

| Previously published groups | States | Potential responses | Paid trials |
|---|---:|---:|---:|
| Numerical filters, 68 | 953 | 11,134 | 2,086 |
| Coding pilot, 12 | 138 | 1,351 | 243 |
| Coding test, 84 | 1,069 | 10,943 | 1,791 |

A state here is one visited set of failures. Its responses include
offers that were already paid successes. These are masked before
purchase. Consequently these counts differ from those of the older
agent which rescores only unpaid offers after every purchase.
The native trace contains ordered IDs and stopping losses. A Python
reader reconstructs each reply from the archived inputs and checks
**every ordered ID, reconstructed reply and final loss** against the
[historical paths](../results/experiment-order/). These are exposed
data. This is a regression test of the method, with no claim of
transfer to a new domain.

Both timed routines build the same first and double failure masks.
The separate routine also checks whether the side can improve the
running optimum before scanning its actions and skips a rescan when
its chosen action is unaffected. Thus the baseline already exploits
several important shortcuts. Each recorded run measures process
CPU time for all 164 groups, after loading the input and warming the
joint implementation. We alternate which routine goes first. Both series
of eight measurements on one busy arm64 machine with Clang and `-O3`
are descriptive. The timed loop compares the purchase vector and
stopping loss against the warm run for every group. The full cold
refit certification, calibration, compilation, input loading and
training occur outside the timed loop. They do not establish the cause of the
slowdown or predict elapsed time on other platforms.

## Reproduce

Run from the project root with the verification requirements. The
comparison against the archived record ignores timing variability.
The two optional timing files must be new. To rerun the initial
version use the [earlier source](https://github.com/nazeeh111/AlgoFoundry/tree/1964d6b051390ea8497bc93b47adf315cf184eb6)
with the same commands. Both versions reproduce the same trace digest.

```sh
mkdir -p build
c++ -O3 -std=c++17 -DNDEBUG bench/replacements.cpp -o build/replacements
python3 -I verification/replacements.py --driver build/replacements \
    --out results/committee/replacements.json \
    --times build/new-times.txt --timing-out build/new-times.json
```

The [prior-art discussion](research.md#what-is-known-about-updating-many-decisions-at-once)
places the construction among shared calculations for conditional
optima. Its contribution here is the exact tie-preserving implementation
for two-attempt policies with cuts. No general priority claim is made.

## Rebuild both versions

A [fresh review](../reviews/replacement-integrity.md) raised questions
about timing boundaries and build attribution. On a new run, the two
[pinned builds](../results/committee/version-readback.json) reproduced
the trace. The median ratios were 1.222 and 1.023 respectively. The
revised implementation's change from 0.999 to 1.023 on the same data
is one reason to avoid claiming a speed improvement. The new hashes
identify the rebuilds. The earlier binary identities were not recorded
at the time of measurement.

With full project history, the following command reads both versions
directly from the Git object database. It does not switch branches.
It checks 216 pinned files in the verification and result directories,
recomputes the lesson digest, and compares each trace with the published
record. The field and signed input files used to reconstruct the lessons
can also be checked against the version used for the rerun.

```sh
git diff --exit-code 0bbe9e109c1827922edee14b19a95cdc881f4736 -- \
    results/fields/cases results/signed/reference model/trial-order.json
python3 -I tools/check_replacements.py --time --out build/rebuild.json
```
