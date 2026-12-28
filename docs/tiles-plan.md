# Can a policy trained on filters and coding reduce experiments in array layout?

The first public version of this file on the project's main branch fixes
the random seed, mathematical definitions, source, checkpoints, controls
and decisions. Use the full 40-character commit ID. Confirm that it is
the remote tip before recording it. No scored sample may be drawn before
that step. Later corrections retain the first seed, the original evidence
and an account of any change. Finish the entire panel without stopping
on partial scores. A broken certificate invalidates the result until it
is repaired and the affected comparisons are repeated. The original
lock is immutable. A correction would use a separately named amendment
with the original revision, changed inputs and their digests, effect,
old evidence and new results. It cannot replace the registration,
change the draw or be passed off as the first analysis.

## Hypothesis and information boundary

The [trained selector](../model/committee.json) uses agreement among the
best and next-best programs to choose a proposal worth testing. A failed
experiment can change which program minimizes loss. The hypothesis is
that the learned interactions reduce the number of new binary judgments
required to certify that program on two unfamiliar layout families.
We test separately whether they improve what is available at a fixed
early budget.

The selector has seen 164 groups of numerical filters and compression
searches. Every one of the 1,708 earlier rows counts as exposed,
including the former air-quality test. We designed the input features,
chart language, eligibility threshold and evaluation. The 64 line and
ball rows in the [development archive](../results/tiles/development.zip)
were used for software checks and comparison design. The archived preflight
covers ten development controls. The training updates use none of
their labels. The two scored families are new to the selector and have
no exposed test examples. The designers know their definitions. This
is transfer between domains within one shared interface for selecting
experiments. It does not evaluate unrestricted algorithm generation.

## Layout and cost

Each task has a finite nonempty set $S$ of nonnegative integer vectors
closed under coordinatewise decreases. A tile shape $r$ has positive
integer side lengths. Partition the origin-aligned grid by the integer
quotients $\lfloor x_i/r_i\rfloor$. Store one dictionary entry for each
occupied tile and allocate all positions in that tile. For a lower set,

$$
H(r)=\#\{q\in\mathbb N_0^d:r\odot q\in S\},\qquad
C(r)=H(r)\prod_i r_i.
$$

Here $\odot$ multiplies coordinates. An occupied tile contains its
lower corner by closure. Conversely each such corner belongs to one
occupied tile. Quotients and remainders reconstruct the index exactly.
The objective is to reduce the dictionary size $H$ under a hard cap
on allocated slots $C$. Neither value is a measurement of elapsed time.

There are two scored families. The first, labelled `rotor`, uses
$\sum_i w_i x_i(x_i+1)/2\le n$. The second, labelled `cross`, uses
$\prod_i (1+w_i x_i)\le n$. Development used weighted sums of coordinates
and of squares. All these regions are lower sets. The capacity is the
smallest power of two at least $|S|$, doubled for positions 0, 2, 4 and
6 in each group.

Use the [frozen generator](../bench/tile_catalog.py) and independently
[reconstruct](../verification/tile_catalog.py) all specifications.
For each family there are 32 batches of eight tasks, 256 tasks per
family and 512 overall. Batches 00 through 15 use dimensions 4 through
6, one unit weight and distinct remaining weights from 2 through 16.
Batches 16 through 31 are the shift, with dimensions 7 through 9, two
unit weights and remaining weights drawn with replacement from 2, 3, 4,
5, 8 and 13. The first family has radii 64, 80, 96, 112 and 128. The
second has 120, 160, 192, 240 and 288. Use the specified digest fields
for draws. Reject only repeated tuples of family, radius and sorted
weights, before any evaluation. A sampling failure stops the experiment.

Independently check for reuse of the entire anonymous menu of a batch.
Renumber proposal IDs by first appearance within each row, discard
problem names, tie salts, gate attributes and row order, and compare
the sorted multisets of the two charts with their tick endpoints.
Identical batches anywhere in this test, the history or the pilot
invalidate the comparison. The accepted verdict must include a matching
identity receipt. A raw score summary alone is insufficient. Report shared individual schedules even if
the complete groups differ. This equality check cannot rule out partial
similarity or common mathematical structure.

## Program language and reference

For each task, generate two paths from unit sides. Write $f_i(k)$ for
the coordinate contribution, including the constant 1 in a product.
Let $h_i$ be the largest index on axis $i$. For chart $j$ in $\{0,1\}$,
advance an axis with $r_i\le h_i$ minimizing $f_i(r_i+j)$. At ties
choose the highest index for chart zero and the lowest for chart one.
Stop when the tile volume alone exceeds the capacity $B$ or there is
no further step. Include the starting shape. Path order uses no
measurements of padded cost for the nontrivial tiles.

Write $V=|S|$, $U=32768$, $c=1$ on chart zero and $c=d$ on chart one.
Let $Q(r)=\prod_i(h_i+cr_i)$, with $Q_0$ its value at unit sides.
The position assigned to a shape is

$$
\left\lfloor\frac{VU(Q(r)-Q_0)}{Q_0\max(1,B-V)}\right\rfloor.
$$

A chart and a shared integer tick $0\le t\le 65536$ choose the nearest
two positions to $2t$ in order, resolving ties by earlier path index.
On each interval it suffices to check the two endpoints against all
alternatives because differences of squared distances are affine.
Merge duplicate ordered action vectors across a batch. For tie order
use the closest tick to $U$, then chart, then tick. A program uses a
constant action or splits the batch once by one descriptor and chooses
independent actions for the two sides. The descriptors are mean weight
times 100 rounded down, largest weight, smallest weight and the floored
ratio $10000 B/V$. Use every split between distinct values. A constant
wins a tie with a split. Then prefer a balanced split, earlier
descriptor, smaller left population and earlier actions. Distinct cuts
count separately in support even when their effects coincide.

Calibrate the minimum feasible entry count across **both complete paths
and every dyadic shape**. This is a finite reference, not a global
optimum over arbitrary mixed side lengths. Doubling any side coarsens
the partition and can at most halve its occupied count in the sense
$2H_{\rm new}\ge H_{\rm old}$. Allocated slots cannot decrease. Prune
infeasible dyadic descendants. Once a side exceeds its extent, further
doublings cannot reduce entries. Use independent forward cumulative
counts and reverse shell multiplication, opposite dyadic traversals
and a cross-check of every calibration charge. Earlier development
used a greedy reference. Exhaustive calibration changed three of 348
ball labels before this registration.

An offered shape succeeds if it fits and eight times its entry count
is at most nine times the reference. Tasks with no eligible offer remain
in every result. Pay zero for success on the first shape, one for success
on the second and two for two failures. A first failure requires the
retry. The program minimizes this sum over a batch. This objective does
not always reward the smallest dictionary among passing layouts. We
also report how often the selected successful shape strictly improves
on the best dyadic count.

## Blind interface and controls

Each actor receives the same anonymized schedules compiled to feature
vectors, representative actions, cuts and common deterministic tie ranks.
Each run starts empty. The parent returns one failure bit only after a
request for an unpaid proposal of the current program. Known successes
are skipped, a failure triggers a refit, and all undisclosed labels are
optimistically successful. If nothing remains to ask, this program
attains its lower bound, certifying an optimum. Every competing cost
can only rise. Since the tie rule is fixed, the returned optimum agrees
with the full-data winner. Replay the purchases independently, including
every hypothetical rejection used by the adaptive controls.

Use the same [native executable](../bench/tile_actor.cpp) in separate
processes. Both encoders must preserve the input bytes when every pilot verdict
is flipped with the anonymous schedules held fixed. The program
receives no filenames, region identities,
reference costs, scores from other actors or inherited training state.
It discards the batch data after each batch. The weights are frozen.
The protocol tests this implementation with a restricted input stream.
It does not rely on isolation from malicious code.

* `hash` uses only the shared tie order. `direct` uses the earlier fitted
  priority. `predicted` uses the previous full-history failure predictor.
  `memory` receives a smoothed failure frequency from historical rows,
  grouped by five public fields. The frequency table is external memory.
* `impact` simulates a further failure for each pending unpaid offer,
  preferring a larger increase of the minimum loss, more rows whose
  ordered pair would change, then smaller first-position share.
  `hybrid` inserts support and near support after the increase.
* `support`, `near`, `uncertainty`, `first-both` and `forced` are fixed
  rules. The last uses the exact one-rejection change. `support` is
  also the first checkpoint and the rule chosen by all seven independent
  one-family fits.
* `update-2` through `update-6` precede `learned`. `linear` was fitted
  without products. `remove-products` deletes the final products without
  refitting. `permuted` fits with labels permuted within a batch.
  `mixed` changes the first exposure of each entire historical batch
  using one fixed permutation, preserving the seven roster sizes and
  the eventual labels. It matches the number of candidate and batch
  prices, with potentially different costs per price. A single ordering
  contrast cannot establish an optimal curriculum.

## Decisions and costs

For every pair compare **paid judgments to certification**. Also inspect
the true loss of the latest program available after 0, 8, 16, 32 and 64
paid judgments per batch. A refit after the last allowed rejection is
included. Keep an already certified answer. A budget is a maximum, with
no borrowing between batches. The reference evaluator can score each
snapshot. It does not return snapshot scores to the agent.

Let $d_i$ be opponent cost minus learned cost in batch $i$. Drop zero
differences. With $m$ remaining differences, calculate the exact fraction
of the $2^m$ possible sign choices whose signed sum is at least the observed
sum. Require a strictly positive saving and a one-sided fraction strictly
below $1/20$ **on each family separately**. This inference assumes
independent exchangeable signs under the null. Shared sampling constraints
may introduce dependence. Costs and signs are exact for the fixed panel.
Pooled results give no substitute for a family.

1. **Transfer** requires all six controls in the first two bullets.
2. **Weight dependence** requires support, near support, linear, permuted
   and removing products.
3. **History** requires all updates 2 through 6. The first is already
   required under weight dependence.
4. **Chronology** requires beating the mixed order.
5. **Complete panel** requires all twenty alternative actors.
6. **Shift** requires the complete panel on each shifted half alone.
7. **Early quality** requires lower true loss at 16 paid judgments
   against the complete panel on each full family.

The first decision is primary. Only the conjunction of all seven can
support the strongest claim here. The separate decisions locate failures.
They cannot be selected after seeing the outcomes as alternative primary
tests. All methods share the trial interface. CPU, training work,
hypothetical probes, data preparation, history access and calibration are
reported separately. Matching trials does not equalize these quantities.
This study includes strong specialized search procedures and frozen
learned rules. It makes no new comparison against a general language agent.

## Reproduction

Run `sh tools/check-tiles.sh pilot` to verify the development archive in
place. After study release, `sh tools/check-tiles.sh study` checks the
registered files and all study records. To generate a fresh run, use
`sh tools/run-tiles.sh study build/my-study` in a clean checkout.
The statements, proposals, purchases and verdicts are deterministic.
Clock observations can differ. `python3 -I tools/tile_lock.py history`
checks that the seed is the first main commit containing this protocol
and that the file inventory is unchanged. It needs complete local history.
