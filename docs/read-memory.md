# What can exact memorization buy?

[Trained lookup](../results/read-memory/stage-5.json) ·
[All training runs](../results/read-memory) ·
[Independent certificate](../results/read-memory-check.json) ·
[Single comparison](read-order.md)

The simple learned verifier uses **4,666 reads** on its 2,160
training paths. Even a program with arbitrary branching on all the
values it has purchased so far needs **4,497**. The best fixed order
needs **5,479**. One conditional therefore achieves 813 of the 982
possible reads saved by access to previously seen values on this
sample. Attaining the last 169 by a lookup keyed on the first
number takes **at least 218 thresholds** if each interval has its
own fixed suffix. The historical and balanced samples show opposite
preferences for those fitted suffixes.

This is a finite empirical statement under the [read protocol](read-plan.md).
The lookup control is a retrospective diagnostic. It did not enter the
prospective comparison and was fitted independently of the new families.
Each path starts from an empty set of readings. A program may have an
arbitrary table of learned parameters. Its **routing** sees only prior
indices and the integer scalars actually read on that path. It cannot
consult task identity, path bits, the geometric thresholds or prices.
All programs stop on the first available valid proof among the common
108 and pay twelve reads if none fires. These are counts of stored
scalars accessed. They exclude training, storage, comparison cost and
the work that produced the scalar values.

## An adaptive lower bound with a matching program

For record $r$ let $\mathcal H_r$ be the supports of proofs that fire.
Even with perfect foreknowledge after purchasing $S$, the total
charge on a path still unsettled then is at least

$$
   L_r(S)=\min_{H\in\mathcal H_r}|S\cup H|.
$$

Use twelve for an empty family. This formula also applies at the
first instant a path settles. It would overcharge a path that has
already stopped. Since no rule can stop after one purchase, we can
apply it to both a common first read and a common pair of reads.

The [first-read table](../results/read-order-check.json) rules out
any root except index 2 at a cost below 5,405. With index 2 fixed
the sum of the individual lower bounds is 4,495. Group examples
by their observed value $X_2=v$. The second read $j$ must agree
within such a group. The lower bound becomes

$$
  \sum_v b_v,\qquad
  b_v=\min_{j\ne2}\sum_{r:X_2=v}L_r(\{2,j\}).
$$

There are 2,085 distinct first values. Exactly two collisions
increase the total, each by one.

| Task | Paths | First value in ticks | Separate lower bounds summed | Common second read |
|---|---|---:|---:|---:|
| `change-20-06-shift` | `00010` and `00011` | 9,845,485 | 5 | 6 |
| `cycle-14-07-standard` | `100100` and `100000` | 9,213,003 | 6 | 7 |

Both pairs even share a task within each collision. The total
lower bound is 4,497. No randomized policy can improve its expectation
under the same restriction, since fixing the random bits gives
a deterministic policy. This is not a bound for a procedure that
chooses its first read using the task geometry.

### Constructing a matching order

The [synthesizer](../algofoundry/read_memory.py) sorts distinct first
values. Within a proposed consecutive interval choose a second index
attaining $b_v$ for **every** value in the interval. For each record
compute the resulting deadline $L_r(\{2,j\})$. For the remainder of
the order add one index at a time. At each deadline at least one whole
proof must already be contained in the purchased set. A deadline of
twelve is automatically achievable. Search over subsets with memoized
failed states. The deadline formulation works because a path cannot
stop earlier than its own lower bound with that pair. If one interval
cannot be extended, finish it at its last feasible value. Repeat on the
uncovered suffix. For a gap use the integer midpoint rounded down.

The resulting table uses 219 intervals. Its execution attains 4,497,
so the lower bound holds with equality even for the unrestricted
adaptive routing problem. This conclusion requires the matching
upper construction. On another instance an arbitrary group might
not admit a common suffix hitting every deadline. The implementation
returns an inconclusive answer if a single value is infeasible or
a different first read is not excluded by the simple bound.

### Certifying the size of the lookup

For every interval except the last, adjoin the **first** value of the
next interval. No common order on that extended block can attain the
sum of its $b_v$. Since no block can offset an excess elsewhere, at
least one threshold must fall in the gaps of that block. Two successive
extended blocks share a value but no gap. This gives 218 distinct
required cuts. The certificate concerns a piecewise constant suffix
order keyed on the first scalar. It places no such lower bound on
programs allowed to branch again after reading more scalars, or on
storage for arbitrary encodings.

The [independent reader](../verification/read_memory.py) obtains each
obstruction by forward search on purchased subsets. At each state
retain the cheapest arrival cost. Arrivals that stop early remain
included in that cost. Add the cheapest possible further reads only for
still unresolved paths and prune when this exceeds the block target.
A surviving completion within the target would contradict the
claimed cut. On the historical sample, 2,705
expanded subsets across all blocks suffice to exclude all such
completions. On the balanced sample 76 cuts suffice and are necessary.

## The cost of fitting the last few percent

| Training sample | Number of records | Best fixed | One comparison | Unrestricted adaptive | Fewest cuts in an optimal first-value table |
|---|---:|---:|---:|---:|---:|
| Stage one | 514 | 1,312 | 1,114 | 1,066 | 67 |
| Stage two | 695 | 1,795 | 1,509 | 1,446 | 84 |
| Stage three | 1,415 | 3,563 | 3,043 | 2,936 | 140 |
| Stage four | 1,802 | 4,570 | 3,920 | 3,766 | 197 |
| Stage five | 2,160 | 5,479 | 4,666 | 4,497 | 218 |
| Balanced | 2,160 | 4,806 | 4,441 | 4,382 | 76 |

The two full schedules share 345 paths. Remove them before comparing
the remaining 1,815 on each side. The two complete samples cover
the same 639 tasks. The remaining historical paths cover 553 tasks
and the remaining balanced paths 634. Only 548 are common to both. Neither sample tests new physics.

| Fit and representation | Historical paths only | Balanced paths only |
|---|---:|---:|
| Historical, one comparison | 3,930 | **3,708** |
| Historical, lookup | **3,779** | 3,843 |
| Balanced, one comparison | **3,936** | 3,704 |
| Balanced, lookup | 4,231 | **3,664** |

Each fitted lookup loses to its own one-comparison control on the other
sample, by 135 or 295 reads. This refutes transfer of the last gains
for the two selected canonical lookups. It does not show that every
empirically optimal table would do so. The interval count and read
minimum are invariant, but the off-sample behavior of tied programs
need not be.

## Two attempts to explain the reversal

First, average the cost difference on each of the 548 common tasks,
then give every task the same weight. This retains 1,791 paths from
the historical sample and 1,623 from the balanced sample. Negative
numbers favor lookup. On historical training the mean difference
changes from −0.0630 on its own paths to **+0.0716** on the other
paths. In that second comparison the lookup loses on 40 tasks, wins
on three and ties on 505. The balanced fit changes from −0.0225 to
**+0.1726**, with 85 losses, six wins and 457 ties on the other sample.
The reversal survives equal weighting. These are descriptive
comparisons, with different path sets within the shared tasks.

Second, give the lookup every possible placement of its cuts in the
gaps of its fitted partition. Keep the orders and the assignment of
training records to intervals fixed. This diagnostic may see the
other sample. For a boundary between training values $a<b$, any
integer cut in $[a,b-1]$ preserves the training behavior. Start at
$a$. When the cut moves across a first reading $v$, replace the
right suffix's cost on that group by the left suffix's cost. The
minimum and maximum cumulative change give the two extremes in
this gap. The gaps are disjoint, so they can be optimized independently.
The [reader](../verification/read_memory.py) reconstructs both
extremizing tables and replays their costs.

| Training sample | Other paths with one comparison | Best lookup placement | Midpoints | Worst placement |
|---|---:|---:|---:|---:|
| Historical | 3,708 | 3,769 | 3,843 | 3,963 |
| Balanced | 3,936 | 4,129 | 4,231 | 4,394 |

All 1,815 other-only paths are included on each row. Moving the
thresholds alone cannot remove the loss for these fitted orders.
Allowing other training partitions or other suffixes is a different
question.

[Try the two collisions in the browser](https://nazeeh111.github.io/research/algofoundry/reading/).

## Reproduce

```sh
sh tools/check-read-memory.sh
```

This retrains all six lookups and checks the fits and both cross-sample
comparisons. It uses [the stored training values](../results/read-store/observations.json).
Run `sh tools/check-read-order.sh` to rebuild those from the input
geometry. The [recorded times](../results/read-memory-time.json)
are from a separate run on a busy shared machine.
